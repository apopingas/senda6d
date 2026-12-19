"""Conversión de ejes ARKit (Y-up) -> Blender (Z-up), Clutch, Yaw offset y Smoothing.

Funciona tanto dentro de Blender (con ``mathutils``) como en Python puro para
pruebas unitarias automatizadas fuera de Blender.
"""

from __future__ import annotations

import math
from typing import Optional

try:
    from mathutils import Quaternion, Vector  # type: ignore[import-not-found]

    HAS_MATHUTILS = True
except ImportError:
    HAS_MATHUTILS = False

    class Vector:  # type: ignore[no-redef]
        """Implementación mínima compatible con mathutils.Vector para tests."""

        __slots__ = ("x", "y", "z")

        def __init__(self, coords=(0.0, 0.0, 0.0)) -> None:
            self.x = float(coords[0])
            self.y = float(coords[1])
            self.z = float(coords[2])

        def copy(self) -> "Vector":
            return Vector((self.x, self.y, self.z))

        def __add__(self, other: "Vector") -> "Vector":
            return Vector((self.x + other.x, self.y + other.y, self.z + other.z))

        def __sub__(self, other: "Vector") -> "Vector":
            return Vector((self.x - other.x, self.y - other.y, self.z - other.z))

        def __mul__(self, scalar: float) -> "Vector":
            return Vector((self.x * scalar, self.y * scalar, self.z * scalar))

        def lerp(self, other: "Vector", factor: float) -> "Vector":
            t = max(0.0, min(1.0, float(factor)))
            return Vector(
                (
                    self.x + (other.x - self.x) * t,
                    self.y + (other.y - self.y) * t,
                    self.z + (other.z - self.z) * t,
                )
            )

        @property
        def length(self) -> float:
            return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

        def __iter__(self):
            yield self.x
            yield self.y
            yield self.z

        def __repr__(self) -> str:
            return f"Vector(({self.x:.6f}, {self.y:.6f}, {self.z:.6f}))"

    class Quaternion:  # type: ignore[no-redef]
        """Implementación mínima compatible con mathutils.Quaternion (w, x, y, z)."""

        __slots__ = ("w", "x", "y", "z")

        def __init__(self, value=(1.0, 0.0, 0.0, 0.0), angle: Optional[float] = None) -> None:
            if angle is not None:
                ax, ay, az = float(value[0]), float(value[1]), float(value[2])
                norm = math.sqrt(ax * ax + ay * ay + az * az)
                if norm < 1e-12:
                    self.w, self.x, self.y, self.z = 1.0, 0.0, 0.0, 0.0
                else:
                    half = float(angle) * 0.5
                    s = math.sin(half) / norm
                    self.w = math.cos(half)
                    self.x = ax * s
                    self.y = ay * s
                    self.z = az * s
            else:
                self.w = float(value[0])
                self.x = float(value[1])
                self.y = float(value[2])
                self.z = float(value[3])

        def copy(self) -> "Quaternion":
            return Quaternion((self.w, self.x, self.y, self.z))

        @property
        def magnitude(self) -> float:
            return math.sqrt(
                self.w * self.w + self.x * self.x + self.y * self.y + self.z * self.z
            )

        def normalized(self) -> "Quaternion":
            m = self.magnitude
            if m < 1e-12:
                return Quaternion((1.0, 0.0, 0.0, 0.0))
            inv = 1.0 / m
            return Quaternion((self.w * inv, self.x * inv, self.y * inv, self.z * inv))

        def conjugated(self) -> "Quaternion":
            return Quaternion((self.w, -self.x, -self.y, -self.z))

        def dot(self, other: "Quaternion") -> float:
            return (
                self.w * other.w
                + self.x * other.x
                + self.y * other.y
                + self.z * other.z
            )

        def __neg__(self) -> "Quaternion":
            return Quaternion((-self.w, -self.x, -self.y, -self.z))

        def __matmul__(self, other):
            if isinstance(other, Vector):
                qv = Quaternion((0.0, other.x, other.y, other.z))
                r = (self @ qv) @ self.conjugated()
                return Vector((r.x, r.y, r.z))
            w1, x1, y1, z1 = self.w, self.x, self.y, self.z
            w2, x2, y2, z2 = other.w, other.x, other.y, other.z
            return Quaternion(
                (
                    w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
                    w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                    w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                    w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
                )
            )

        def slerp(self, other: "Quaternion", factor: float) -> "Quaternion":
            t = max(0.0, min(1.0, float(factor)))
            a = self.normalized()
            b = other.normalized()
            dot = a.dot(b)
            if dot < 0.0:
                b = -b
                dot = -dot
            if dot > 0.9995:
                return Quaternion(
                    (
                        a.w + (b.w - a.w) * t,
                        a.x + (b.x - a.x) * t,
                        a.y + (b.y - a.y) * t,
                        a.z + (b.z - a.z) * t,
                    )
                ).normalized()
            dot = max(-1.0, min(1.0, dot))
            theta_0 = math.acos(dot)
            sin_theta_0 = math.sin(theta_0)
            theta = theta_0 * t
            s0 = math.cos(theta) - dot * math.sin(theta) / sin_theta_0
            s1 = math.sin(theta) / sin_theta_0
            return Quaternion(
                (
                    s0 * a.w + s1 * b.w,
                    s0 * a.x + s1 * b.x,
                    s0 * a.y + s1 * b.y,
                    s0 * a.z + s1 * b.z,
                )
            ).normalized()

        def __repr__(self) -> str:
            return (
                f"Quaternion(({self.w:.6f}, {self.x:.6f}, {self.y:.6f}, {self.z:.6f}))"
            )


ORIENTATION_LANDSCAPE = "LANDSCAPE"
ORIENTATION_PORTRAIT = "PORTRAIT"

# +90° alrededor de X para transformar Y-up (ARKit) -> Z-up (Blender)
_ARKIT_TO_BLENDER_Q = Quaternion((1.0, 0.0, 0.0), math.pi / 2.0)
# -90° alrededor de Z local cuando se graba en vertical (Portrait)
_PORTRAIT_CORRECTION_Q = Quaternion((0.0, 0.0, 1.0), -math.pi / 2.0)


def arkit_pos_to_blender(px: float, py: float, pz: float) -> Vector:
    """Convierte posición mundial de ARKit (Y-up) a Blender (Z-up)."""
    return Vector((px, -pz, py))


def arkit_quat_to_blender(
    qx: float,
    qy: float,
    qz: float,
    qw: float,
    orientation: str = ORIENTATION_LANDSCAPE,
) -> Quaternion:
    """Convierte cuaternión (x, y, z, w) de ARKit (Y-up) a Blender (Z-up).

    mathutils.Quaternion recibe (w, x, y, z).
    En Portrait se aplica una multiplicación por la derecha de -90° en Z.
    """
    q_arkit = Quaternion((qw, qx, qy, qz))
    if q_arkit.magnitude < 1e-8:
        q_arkit = Quaternion((1.0, 0.0, 0.0, 0.0))
    else:
        q_arkit = q_arkit.normalized()

    q_bl = (_ARKIT_TO_BLENDER_Q @ q_arkit).normalized()
    if orientation == ORIENTATION_PORTRAIT:
        q_bl = (q_bl @ _PORTRAIT_CORRECTION_Q).normalized()
    return q_bl


def shortest_slerp(current: Quaternion, target: Quaternion, alpha: float) -> Quaternion:
    """Interpolación esférica (SLERP) por el camino más corto evitando giros de 360°."""
    cur = current.normalized()
    tgt = target.normalized()
    if cur.dot(tgt) < 0.0:
        tgt = -tgt
    return cur.slerp(tgt, alpha).normalized()


def smoothing_to_alpha(smoothing: float, dt: float, ref_hz: float = 60.0) -> float:
    """Convierte un parámetro de suavizado [0.0..0.98] en factor EMA dependiente de dt.

    - smoothing = 0.0 -> alpha = 1.0 (sin retraso, respuesta instantánea)
    - smoothing cercano a 1.0 -> movimiento más suave y amortiguado
    """
    s = max(0.0, min(0.98, float(smoothing)))
    if s <= 1e-6:
        return 1.0
    if dt <= 0.0:
        return 1.0 - s
    steps = dt * ref_hz
    return 1.0 - math.pow(s, steps)


def extract_yaw_z(q: Quaternion) -> float:
    """Extrae el ángulo yaw (rotación alrededor del eje Z del mundo) de un cuaternión."""
    qn = q.normalized()
    siny_cosp = 2.0 * (qn.w * qn.z + qn.x * qn.y)
    cosy_cosp = 1.0 - 2.0 * (qn.y * qn.y + qn.z * qn.z)
    return math.atan2(siny_cosp, cosy_cosp)


class VCamSolver:
    """Gestiona ancla de Clutch, Yaw offset (Set Rest Pose / Recenter) y EMA."""

    def __init__(self) -> None:
        self.camera_anchor_pos: Vector = Vector((0.0, 0.0, 0.0))
        self.phone_anchor_pos: Optional[Vector] = None
        self.yaw_offset: float = 0.0
        self.yaw_offset_quat: Quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))

        self.current_pos: Optional[Vector] = None
        self.current_rot: Optional[Quaternion] = None
        self._last_raw_pos: Optional[Vector] = None
        self._last_raw_rot: Optional[Quaternion] = None
        self._prev_clutch: bool = False
        self._prev_recenter: bool = False
        self._initialized_from_camera: bool = False

    def reset(self) -> None:
        self.camera_anchor_pos = Vector((0.0, 0.0, 0.0))
        self.phone_anchor_pos = None
        self.yaw_offset = 0.0
        self.yaw_offset_quat = Quaternion((1.0, 0.0, 0.0, 0.0))
        self.current_pos = None
        self.current_rot = None
        self._last_raw_pos = None
        self._last_raw_rot = None
        self._prev_clutch = False
        self._prev_recenter = False
        self._initialized_from_camera = False

    def bind_camera_pose(self, cam_pos: Vector, cam_rot: Quaternion) -> None:
        """Sincroniza el estado inicial con la posición/rotación actual de la cámara."""
        self.camera_anchor_pos = cam_pos.copy()
        self.current_pos = cam_pos.copy()
        self.current_rot = cam_rot.normalized()
        self.phone_anchor_pos = (
            self._last_raw_pos.copy() if self._last_raw_pos is not None else None
        )
        self._initialized_from_camera = True

    def set_rest_pose(self, cam_pos: Vector, cam_rot: Quaternion) -> None:
        """Fija la pose actual del teléfono como nueva referencia (Yaw offset + ancla).

        Mantiene la posición actual de la cámara y alinea el rumbo horizontal (yaw)
        del teléfono con la orientación actual de la cámara sin teletransportación.
        """
        self.camera_anchor_pos = cam_pos.copy()
        self.current_pos = cam_pos.copy()
        self.current_rot = cam_rot.normalized()
        if self._last_raw_pos is not None:
            self.phone_anchor_pos = self._last_raw_pos.copy()
        if self._last_raw_rot is not None:
            raw_yaw = extract_yaw_z(self._last_raw_rot)
            cam_yaw = extract_yaw_z(cam_rot)
            self.yaw_offset = cam_yaw - raw_yaw
            self.yaw_offset_quat = Quaternion((0.0, 0.0, 1.0), self.yaw_offset).normalized()
        self._initialized_from_camera = True

    def update(
        self,
        px: float,
        py: float,
        pz: float,
        qx: float,
        qy: float,
        qz: float,
        qw: float,
        *,
        cam_pos: Vector,
        cam_rot: Quaternion,
        clutch_active: bool,
        recenter_pressed: bool = False,
        orientation: str = ORIENTATION_LANDSCAPE,
        movement_scale: float = 1.0,
        pos_smoothing: float = 0.0,
        rot_smoothing: float = 0.0,
        dt: float = 1.0 / 60.0,
        lock_x: bool = False,
        lock_y: bool = False,
        lock_z: bool = False,
        lock_rot: bool = False,
    ) -> tuple[Vector, Quaternion, bool]:
        """Calcula la nueva pose (pos, rot) de la cámara en Blender.

        Devuelve ``(new_pos, new_rot, did_move)``.
        Si ``clutch_active`` es False, la cámara permanece congelada y su posición
        actual queda guardada como nueva ancla.
        """
        raw_pos = arkit_pos_to_blender(px, py, pz)
        raw_rot = arkit_quat_to_blender(qx, qy, qz, qw, orientation=orientation)

        self._last_raw_pos = raw_pos
        self._last_raw_rot = raw_rot

        if not self._initialized_from_camera:
            self.bind_camera_pose(cam_pos, cam_rot)

        # Flanco de subida del botón Recenter (bit 2)
        if recenter_pressed and not self._prev_recenter:
            self.set_rest_pose(
                self.current_pos if self.current_pos is not None else cam_pos,
                self.current_rot if self.current_rot is not None else cam_rot,
            )
        self._prev_recenter = recenter_pressed

        if not clutch_active:
            if self._prev_clutch:
                # Al soltar Clutch: congelar cámara y guardar posición actual como nueva ancla
                frozen_pos = self.current_pos if self.current_pos is not None else cam_pos
                self.camera_anchor_pos = frozen_pos.copy()
                self.phone_anchor_pos = raw_pos.copy()
            self._prev_clutch = False
            assert self.current_pos is not None and self.current_rot is not None
            return self.current_pos.copy(), self.current_rot.copy(), False

        # Flanco de subida de Clutch: fijar nueva ancla física sin teletransportación
        if not self._prev_clutch or self.phone_anchor_pos is None:
            self.phone_anchor_pos = raw_pos.copy()
            if self.current_pos is not None:
                self.camera_anchor_pos = self.current_pos.copy()
            else:
                self.camera_anchor_pos = cam_pos.copy()
        self._prev_clutch = True

        # Desplazamiento relativo escalado y rotado por yaw_offset
        delta_phone = raw_pos - self.phone_anchor_pos
        delta_world = self.yaw_offset_quat @ (delta_phone * float(movement_scale))
        target_pos = self.camera_anchor_pos + delta_world
        if lock_x:
            target_pos = Vector((self.camera_anchor_pos.x, target_pos.y, target_pos.z))
        if lock_y:
            target_pos = Vector((target_pos.x, self.camera_anchor_pos.y, target_pos.z))
        if lock_z:
            target_pos = Vector((target_pos.x, target_pos.y, self.camera_anchor_pos.z))

        target_rot = (
            self.current_rot.normalized()
            if (lock_rot and self.current_rot is not None)
            else (self.yaw_offset_quat @ raw_rot).normalized()
        )

        if self.current_pos is None:
            self.current_pos = target_pos.copy()
        else:
            alpha_pos = smoothing_to_alpha(pos_smoothing, dt)
            self.current_pos = self.current_pos.lerp(target_pos, alpha_pos)

        if self.current_rot is None:
            self.current_rot = target_rot.copy()
        elif not lock_rot:
            alpha_rot = smoothing_to_alpha(rot_smoothing, dt)
            self.current_rot = shortest_slerp(self.current_rot, target_rot, alpha_rot)

        return self.current_pos.copy(), self.current_rot.copy(), True
