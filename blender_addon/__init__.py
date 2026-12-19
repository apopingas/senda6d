"""Add-on Blender 4.2+ / 5.x: Cámara Virtual 6DOF (iOS ARKit -> UDP 52 bytes)."""

from __future__ import annotations

import time
from typing import Optional

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from mathutils import Quaternion, Vector

from .math_utils import ORIENTATION_LANDSCAPE, ORIENTATION_PORTRAIT, VCamSolver, smoothing_to_alpha
from .protocol import DEFAULT_PORT, DISCOVERY_PORT
from .udp_server import UDPVCamServer, get_local_lan_ip

bl_info = {
    "name": "Senda6D",
    "author": "apopingas",
    "version": (1, 1, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > Senda6D",
    "description": "Receptor UDP de 52 bytes para cámara virtual 6DOF desde iPhone sin streaming de video",
    "category": "Camera",
}

TIMER_INTERVAL = 1.0 / 60.0  # 60 Hz


class _RuntimeState:
    def __init__(self) -> None:
        self.server = UDPVCamServer()
        self.solver = VCamSolver()
        self.cached_lan_ip: str = "127.0.0.1"
        self.last_tick_time: float = 0.0
        self.last_keyframed_frame: Optional[int] = None
        self.last_ui_redraw_time: float = 0.0
        self.timer_registered: bool = False
        self.prev_play_toggle: bool = False
        self.prev_recording: bool = False

    def reset_tracking(self) -> None:
        self.solver.reset()
        self.last_tick_time = 0.0
        self.last_keyframed_frame = None
        self.prev_play_toggle = False
        self.prev_recording = False


runtime_state = _RuntimeState()


def _poll_camera(self, obj: bpy.types.Object) -> bool:
    return obj.type == "CAMERA"


def _resolve_target_camera(context: bpy.types.Context) -> Optional[bpy.types.Object]:
    settings = context.scene.vcam6dof_settings
    cam = settings.target_camera
    if cam is not None and cam.type == "CAMERA":
        return cam
    if context.scene.camera is not None and context.scene.camera.type == "CAMERA":
        return context.scene.camera
    return None


def _tag_redraw_view3d() -> None:
    wm = bpy.context.window_manager
    if wm is None:
        return
    for window in wm.windows:
        screen = window.screen
        if screen is None:
            continue
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _switch_to_camera_view() -> None:
    wm = bpy.context.window_manager
    if wm is None:
        return
    for window in wm.windows:
        screen = window.screen
        if screen is None:
            continue
        for area in screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.region_3d.view_perspective = "CAMERA"
                        return


def _toggle_timeline_play() -> None:
    try:
        bpy.ops.screen.animation_play()
    except RuntimeError:
        pass


def _timer_callback() -> Optional[float]:
    if not runtime_state.server.is_running:
        runtime_state.timer_registered = False
        return None

    now = time.monotonic()
    dt = now - runtime_state.last_tick_time if runtime_state.last_tick_time > 0.0 else TIMER_INTERVAL
    dt = max(1.0 / 240.0, min(0.1, dt))
    runtime_state.last_tick_time = now

    scene = bpy.context.scene
    if scene is None or not hasattr(scene, "vcam6dof_settings"):
        return TIMER_INTERVAL

    settings = scene.vcam6dof_settings
    pkt, _hz, age, _count = runtime_state.server.get_snapshot()

    # Refrescar panel N a ~10 Hz para mostrar Hz/estado sin sobrecargar la UI
    if now - runtime_state.last_ui_redraw_time >= 0.1:
        runtime_state.last_ui_redraw_time = now
        _tag_redraw_view3d()

    if pkt is None or age > 1.0:
        return TIMER_INTERVAL

    # Flanco de subida de Play/Stop desde el iPhone (bit 3)
    if pkt.is_play_toggle and not runtime_state.prev_play_toggle:
        _toggle_timeline_play()
    runtime_state.prev_play_toggle = pkt.is_play_toggle

    # Opcional: iniciar/detener reproducción automáticamente al cambiar REC
    if settings.auto_play_on_rec and pkt.is_recording != runtime_state.prev_recording:
        _toggle_timeline_play()
    runtime_state.prev_recording = pkt.is_recording

    cam = _resolve_target_camera(bpy.context)
    if cam is None:
        return TIMER_INTERVAL

    if cam.rotation_mode != "QUATERNION":
        cam.rotation_mode = "QUATERNION"

    clutch_active = True if settings.ignore_clutch else pkt.is_clutch

    new_pos, new_rot, did_move = runtime_state.solver.update(
        pkt.px,
        pkt.py,
        pkt.pz,
        pkt.qx,
        pkt.qy,
        pkt.qz,
        pkt.qw,
        cam_pos=cam.location.copy(),
        cam_rot=cam.rotation_quaternion.copy(),
        clutch_active=clutch_active,
        recenter_pressed=pkt.is_recenter,
        orientation=settings.orientation,
        movement_scale=settings.movement_scale,
        pos_smoothing=settings.pos_smoothing,
        rot_smoothing=settings.rot_smoothing,
        dt=dt,
        lock_x=settings.lock_x,
        lock_y=settings.lock_y,
        lock_z=settings.lock_z,
        lock_rot=settings.lock_rot,
    )

    if did_move:
        cam.location = Vector((new_pos.x, new_pos.y, new_pos.z))
        cam.rotation_quaternion = Quaternion((new_rot.w, new_rot.x, new_rot.y, new_rot.z))

    # Aplicar distancia focal en vivo de forma suave (zoom cinematográfico)
    lens_updated = False
    if settings.apply_focal_length and pkt.focal_mm > 1.0:
        target_lens = max(5.0, min(300.0, float(pkt.focal_mm)))
        alpha_lens = smoothing_to_alpha(settings.lens_smoothing, dt)
        cam.data.lens = cam.data.lens + (target_lens - cam.data.lens) * alpha_lens
        lens_updated = True

    # Insertar keyframes únicamente cuando cambia frame_current
    should_record = settings.auto_keyframe_on_rec and pkt.is_recording
    if should_record:
        cur_frame = scene.frame_current
        if cur_frame != runtime_state.last_keyframed_frame:
            cam.keyframe_insert(data_path="location", frame=cur_frame)
            cam.keyframe_insert(data_path="rotation_quaternion", frame=cur_frame)
            if lens_updated:
                cam.data.keyframe_insert(data_path="lens", frame=cur_frame)
            runtime_state.last_keyframed_frame = cur_frame
    else:
        runtime_state.last_keyframed_frame = None

    return TIMER_INTERVAL


class VCam6DOFSettings(bpy.types.PropertyGroup):
    port: IntProperty(
        name="Puerto UDP",
        description="Puerto UDP local para recibir paquetes de 52 bytes",
        default=DEFAULT_PORT,
        min=1024,
        max=65535,
    )
    enable_discovery: BoolProperty(
        name="Auto-descubrimiento LAN",
        description=f"Responde beacons UDP en el puerto {DISCOVERY_PORT} para que el iPhone encuentre tu PC solo",
        default=True,
    )
    target_camera: PointerProperty(
        name="Cámara",
        description="Cámara de Blender que recibirá el movimiento 6DOF",
        type=bpy.types.Object,
        poll=_poll_camera,
    )
    movement_scale: FloatProperty(
        name="Movement Scale",
        description="Escala del desplazamiento físico del iPhone en metros",
        default=1.0,
        min=0.05,
        max=20.0,
        soft_max=5.0,
    )
    pos_smoothing: FloatProperty(
        name="Pos Smoothing",
        description="Suavizado EMA para la posición (0 = instantáneo)",
        default=0.25,
        min=0.0,
        max=0.95,
        subtype="FACTOR",
    )
    rot_smoothing: FloatProperty(
        name="Rot Smoothing",
        description="Suavizado SLERP para la rotación (0 = instantáneo)",
        default=0.20,
        min=0.0,
        max=0.95,
        subtype="FACTOR",
    )
    orientation: EnumProperty(
        name="Orientación",
        description="Orientación en la que sujetas el iPhone",
        items=[
            (ORIENTATION_LANDSCAPE, "Landscape", "Horizontal (nativo de ARKit)"),
            (ORIENTATION_PORTRAIT, "Portrait", "Vertical (aplica -90° en Z local)"),
        ],
        default=ORIENTATION_LANDSCAPE,
    )
    apply_focal_length: BoolProperty(
        name="Aplicar lente (focal_mm)",
        description="Actualiza la distancia focal de la cámara si el iPhone envía un valor mayor a 0",
        default=True,
    )
    lens_smoothing: FloatProperty(
        name="Lens Smoothing",
        description="Suavizado cinematográfico del zoom (0 = instantáneo, 0.85 = muy suave)",
        default=0.80,
        min=0.0,
        max=0.96,
        subtype="FACTOR",
    )
    auto_keyframe_on_rec: BoolProperty(
        name="Keyframes al grabar (REC)",
        description="Inserta keyframes de posición y rotación cuando REC está activo y cambia frame_current",
        default=True,
    )
    auto_play_on_rec: BoolProperty(
        name="Play/Stop automático con REC",
        description="Inicia o detiene la línea de tiempo automáticamente al pulsar REC en el iPhone",
        default=False,
    )
    auto_camera_view: BoolProperty(
        name="Vista cámara al iniciar",
        description="Cambia el Viewport 3D a la vista de cámara al pulsar Start Server",
        default=True,
    )
    ignore_clutch: BoolProperty(
        name="Ignorar Clutch (siempre libre)",
        description="Mueve la cámara sin necesidad de mantener pulsado el botón Clutch",
        default=False,
    )
    lock_x: BoolProperty(
        name="Lock X",
        description="Bloquea el desplazamiento en el eje X",
        default=False,
    )
    lock_y: BoolProperty(
        name="Lock Y",
        description="Bloquea el desplazamiento en el eje Y",
        default=False,
    )
    lock_z: BoolProperty(
        name="Lock Z",
        description="Bloquea el desplazamiento vertical (modo dolly / steadicam)",
        default=False,
    )
    lock_rot: BoolProperty(
        name="Lock Rotación",
        description="Bloquea la rotación de la cámara",
        default=False,
    )


class VCAM6DOF_OT_StartServer(bpy.types.Operator):
    bl_idname = "vcam6dof.start_server"
    bl_label = "Start VCam UDP Server"
    bl_description = "Inicia la escucha UDP de paquetes 6DOF de 52 bytes"

    def execute(self, context: bpy.types.Context) -> set[str]:
        settings = context.scene.vcam6dof_settings
        runtime_state.cached_lan_ip = get_local_lan_ip()
        runtime_state.reset_tracking()
        runtime_state.server.enable_discovery = settings.enable_discovery
        runtime_state.server.discovery_port = DISCOVERY_PORT

        cam = _resolve_target_camera(context)
        if cam is not None:
            if cam.rotation_mode != "QUATERNION":
                cam.rotation_mode = "QUATERNION"
            if settings.target_camera is None:
                settings.target_camera = cam
            runtime_state.solver.bind_camera_pose(
                cam.location.copy(),
                cam.rotation_quaternion.copy(),
            )

        try:
            runtime_state.server.start(port=settings.port)
        except OSError as exc:
            self.report({"ERROR"}, f"No se pudo abrir UDP :{settings.port}: {exc}")
            return {"CANCELLED"}

        if settings.auto_camera_view:
            _switch_to_camera_view()

        if not runtime_state.timer_registered:
            bpy.app.timers.register(_timer_callback, first_interval=TIMER_INTERVAL)
            runtime_state.timer_registered = True

        self.report(
            {"INFO"},
            f"VCam 6DOF escuchando en {runtime_state.cached_lan_ip}:{settings.port} (UDP)",
        )
        return {"FINISHED"}


class VCAM6DOF_OT_StopServer(bpy.types.Operator):
    bl_idname = "vcam6dof.stop_server"
    bl_label = "Stop VCam UDP Server"
    bl_description = "Detiene la escucha UDP"

    def execute(self, context: bpy.types.Context) -> set[str]:
        runtime_state.server.stop()
        if runtime_state.timer_registered and bpy.app.timers.is_registered(_timer_callback):
            bpy.app.timers.unregister(_timer_callback)
        runtime_state.timer_registered = False
        _tag_redraw_view3d()
        self.report({"INFO"}, "VCam 6DOF detenido")
        return {"FINISHED"}


class VCAM6DOF_OT_SetRestPose(bpy.types.Operator):
    bl_idname = "vcam6dof.set_rest_pose"
    bl_label = "Set Rest Pose"
    bl_description = "Alinea el ancla y el rumbo horizontal (yaw) con la posición actual del iPhone"

    def execute(self, context: bpy.types.Context) -> set[str]:
        cam = _resolve_target_camera(context)
        if cam is None:
            self.report({"WARNING"}, "Selecciona una cámara objetivo primero")
            return {"CANCELLED"}
        if cam.rotation_mode != "QUATERNION":
            cam.rotation_mode = "QUATERNION"
        runtime_state.solver.set_rest_pose(
            cam.location.copy(),
            cam.rotation_quaternion.copy(),
        )
        self.report({"INFO"}, "Rest Pose actualizada")
        return {"FINISHED"}


class VCAM6DOF_OT_UseActiveCamera(bpy.types.Operator):
    bl_idname = "vcam6dof.use_active_camera"
    bl_label = "Use Active Camera"
    bl_description = "Asigna la cámara activa de la escena como objetivo"

    def execute(self, context: bpy.types.Context) -> set[str]:
        cam = context.scene.camera
        if cam is None or cam.type != "CAMERA":
            self.report({"WARNING"}, "No hay una cámara activa en la escena")
            return {"CANCELLED"}
        context.scene.vcam6dof_settings.target_camera = cam
        return {"FINISHED"}


class VCAM6DOF_OT_CopyIP(bpy.types.Operator):
    bl_idname = "vcam6dof.copy_ip"
    bl_label = "Copy LAN IP"
    bl_description = "Copia la IP LAN local al portapapeles"

    def execute(self, context: bpy.types.Context) -> set[str]:
        runtime_state.cached_lan_ip = get_local_lan_ip()
        context.window_manager.clipboard = runtime_state.cached_lan_ip
        self.report({"INFO"}, f"IP copiada: {runtime_state.cached_lan_ip}")
        return {"FINISHED"}


class VCAM6DOF_OT_InsertKeyframe(bpy.types.Operator):
    bl_idname = "vcam6dof.insert_keyframe"
    bl_label = "Insert Keyframe"
    bl_description = "Inserta un keyframe de posición, rotación y lente en el fotograma actual"

    def execute(self, context: bpy.types.Context) -> set[str]:
        cam = _resolve_target_camera(context)
        if cam is None:
            self.report({"WARNING"}, "Selecciona una cámara objetivo primero")
            return {"CANCELLED"}
        if cam.rotation_mode != "QUATERNION":
            cam.rotation_mode = "QUATERNION"
        frame = context.scene.frame_current
        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        cam.data.keyframe_insert(data_path="lens", frame=frame)
        self.report({"INFO"}, f"Keyframe insertado en frame {frame}")
        return {"FINISHED"}


class VCAM6DOF_OT_TogglePlay(bpy.types.Operator):
    bl_idname = "vcam6dof.toggle_play"
    bl_label = "Play / Pause"
    bl_description = "Inicia o detiene la reproducción de la línea de tiempo"

    def execute(self, context: bpy.types.Context) -> set[str]:
        _toggle_timeline_play()
        return {"FINISHED"}


# Importar panel después de definir runtime_state
from .ui import VCAM6DOF_PT_MainPanel  # noqa: E402

_CLASSES = (
    VCam6DOFSettings,
    VCAM6DOF_OT_StartServer,
    VCAM6DOF_OT_StopServer,
    VCAM6DOF_OT_SetRestPose,
    VCAM6DOF_OT_UseActiveCamera,
    VCAM6DOF_OT_CopyIP,
    VCAM6DOF_OT_InsertKeyframe,
    VCAM6DOF_OT_TogglePlay,
    VCAM6DOF_PT_MainPanel,
)


def register() -> None:
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.vcam6dof_settings = PointerProperty(type=VCam6DOFSettings)
    runtime_state.cached_lan_ip = get_local_lan_ip()


def unregister() -> None:
    runtime_state.server.stop()
    if runtime_state.timer_registered and bpy.app.timers.is_registered(_timer_callback):
        bpy.app.timers.unregister(_timer_callback)
    runtime_state.timer_registered = False

    if hasattr(bpy.types.Scene, "vcam6dof_settings"):
        del bpy.types.Scene.vcam6dof_settings

    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
