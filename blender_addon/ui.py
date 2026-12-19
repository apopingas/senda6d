"""Panel N en el Viewport 3D para controlar VCam 6DOF."""

from __future__ import annotations

import bpy

from . import runtime_state


class VCAM6DOF_PT_MainPanel(bpy.types.Panel):
    bl_label = "Senda6D"
    bl_idname = "VCAM6DOF_PT_main_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Senda6D"

    def draw(self, context: bpy.types.Context) -> None:
        layout = self.layout
        settings = context.scene.vcam6dof_settings
        server = runtime_state.server
        running = server.is_running

        # Estado y red
        box_net = layout.box()
        box_net.label(text="Conexión UDP", icon="NETWORK_DRIVE")
        row_ip = box_net.row(align=True)
        row_ip.label(text=f"IP LAN: {runtime_state.cached_lan_ip}")
        row_ip.operator("vcam6dof.copy_ip", text="", icon="COPYDOWN")
        box_net.prop(settings, "port")
        box_net.prop(settings, "enable_discovery")

        row_btn = box_net.row(align=True)
        row_btn.scale_y = 1.3
        if running:
            row_btn.operator("vcam6dof.stop_server", text="Stop Server", icon="PAUSE")
        else:
            row_btn.operator("vcam6dof.start_server", text="Start Server", icon="PLAY")

        # Telemetría
        pkt, hz, age, count = server.get_snapshot()
        row_stat = box_net.row()
        if running:
            if pkt is not None and age < 1.0:
                status_text = f"Recibiendo: {hz:.0f} Hz ({count} pkts)"
                row_stat.label(text=status_text, icon="CHECKMARK")
            else:
                row_stat.label(text=f"Esperando iPhone... ({hz:.0f} Hz)", icon="TIME")
        else:
            row_stat.label(text="Servidor detenido (0 Hz)", icon="X")

        if running and pkt is not None and age < 1.0:
            row_flags = box_net.row(align=True)
            row_flags.label(
                text="REC: ON" if pkt.is_recording else "REC: OFF",
                icon="REC" if pkt.is_recording else "RADIOBUT_OFF",
            )
            row_flags.label(
                text="CLUTCH: ON" if pkt.is_clutch else "CLUTCH: HOLD",
                icon="LOCKED" if not pkt.is_clutch else "UNLOCKED",
            )
            box_net.label(
                text=f"Pos: {pkt.px:+.2f}  {pkt.py:+.2f}  {pkt.pz:+.2f} m",
                icon="EMPTY_ARROWS",
            )
            if pkt.focal_mm > 1.0:
                box_net.label(text=f"Lente iPhone: {pkt.focal_mm:.1f} mm", icon="CAMERA_DATA")

        if server.last_error:
            err_box = box_net.box()
            err_box.label(text=server.last_error, icon="ERROR")

        # Cámara objetivo
        box_cam = layout.box()
        box_cam.label(text="Cámara Objetivo", icon="CAMERA_DATA")
        row_cam = box_cam.row(align=True)
        row_cam.prop(settings, "target_camera", text="")
        row_cam.operator("vcam6dof.use_active_camera", text="", icon="EYEDROPPER")
        box_cam.prop(settings, "apply_focal_length")
        if settings.apply_focal_length:
            box_cam.prop(settings, "lens_smoothing")
        box_cam.prop(settings, "auto_camera_view")

        # Controles de movimiento y suavizado
        box_ctrl = layout.box()
        box_ctrl.label(text="Control 6DOF", icon="ORIENTATION_LOCAL")
        box_ctrl.prop(settings, "orientation", expand=True)
        box_ctrl.prop(settings, "movement_scale")
        box_ctrl.prop(settings, "pos_smoothing")
        box_ctrl.prop(settings, "rot_smoothing")
        box_ctrl.prop(settings, "ignore_clutch")

        row_locks = box_ctrl.row(align=True)
        row_locks.prop(settings, "lock_x", toggle=True)
        row_locks.prop(settings, "lock_y", toggle=True)
        row_locks.prop(settings, "lock_z", toggle=True)
        row_locks.prop(settings, "lock_rot", text="Rot", toggle=True)

        row_rest = box_ctrl.row()
        row_rest.scale_y = 1.2
        row_rest.operator("vcam6dof.set_rest_pose", text="Set Rest Pose", icon="SNAP_ON")

        # Grabación y timeline
        box_rec = layout.box()
        box_rec.label(text="Timeline y Grabación", icon="KEYTYPE_KEYFRAME_VEC")
        box_rec.prop(settings, "auto_keyframe_on_rec")
        box_rec.prop(settings, "auto_play_on_rec")
        row_tl = box_rec.row(align=True)
        row_tl.operator("vcam6dof.toggle_play", text="Play / Pause", icon="PLAY")
        row_tl.operator("vcam6dof.insert_keyframe", text="Key", icon="KEY_HLT")
