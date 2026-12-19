"""Prueba de integración real dentro de Blender headless (register/unregister + mathutils).

Ejecución:
    blender --background --python tests/test_blender_headless.py
"""

from __future__ import annotations

from pathlib import Path
import sys

import bpy  # type: ignore[import-not-found]
from mathutils import Quaternion, Vector  # type: ignore[import-not-found]

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import blender_addon  # noqa: E402
from blender_addon.math_utils import HAS_MATHUTILS, VCamSolver, arkit_quat_to_blender  # noqa: E402


def main() -> None:
    assert HAS_MATHUTILS, "mathutils real de Blender debería estar disponible"

    # 1. Registrar add-on
    blender_addon.register()
    assert hasattr(bpy.types.Scene, "vcam6dof_settings"), "No se registró vcam6dof_settings"
    assert hasattr(bpy.ops.vcam6dof, "start_server"), "Falta operador start_server"
    assert hasattr(bpy.ops.vcam6dof, "stop_server"), "Falta operador stop_server"
    assert hasattr(bpy.ops.vcam6dof, "set_rest_pose"), "Falta operador set_rest_pose"
    assert hasattr(bpy.ops.vcam6dof, "copy_ip"), "Falta operador copy_ip"
    assert hasattr(bpy.ops.vcam6dof, "insert_keyframe"), "Falta operador insert_keyframe"
    assert hasattr(bpy.ops.vcam6dof, "toggle_play"), "Falta operador toggle_play"

    # 2. Verificar solver con mathutils.Vector y mathutils.Quaternion reales
    cam = bpy.context.scene.camera
    assert cam is not None, "La escena por defecto debe tener una cámara"
    cam.rotation_mode = "QUATERNION"

    solver = VCamSolver()
    base_pos = Vector((0.0, -5.0, 2.0))
    base_rot = arkit_quat_to_blender(0.0, 0.0, 0.0, 1.0)
    p0, r0, moved0 = solver.update(
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0,
        cam_pos=base_pos, cam_rot=base_rot, clutch_active=True,
    )
    assert moved0 and isinstance(p0, Vector) and isinstance(r0, Quaternion)

    p1, _r1, moved1 = solver.update(
        1.0, 0.0, -2.0, 0.0, 0.0, 0.0, 1.0,
        cam_pos=p0, cam_rot=r0, clutch_active=True, lock_z=True,
    )
    assert moved1
    assert abs(p1.x - 1.0) < 1e-4, f"X esperado 1.0, obtenido {p1.x}"
    assert abs(p1.y - (-3.0)) < 1e-4, f"Y esperado -3.0, obtenido {p1.y}"
    assert abs(p1.z - 2.0) < 1e-4, f"Z bloqueado esperado 2.0, obtenido {p1.z}"

    # 3. Verificar operador de keyframe manual
    bpy.context.scene.vcam6dof_settings.target_camera = cam
    res = bpy.ops.vcam6dof.insert_keyframe()
    assert res == {"FINISHED"}, f"insert_keyframe falló: {res}"

    # 4. Verificar desregistro limpio
    blender_addon.unregister()
    assert not hasattr(bpy.types.Scene, "vcam6dof_settings"), "No se limpió vcam6dof_settings"

    print("BLENDER_HEADLESS_TEST_OK")


if __name__ == "__main__":
    main()
