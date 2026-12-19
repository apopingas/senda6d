"""Tests unitarios para el protocolo UDP de 52 bytes y la matemática 6DOF."""

from __future__ import annotations

import math
from pathlib import Path
import struct
import sys
import unittest

# Permitir importar blender_addon sin instalarlo ni abrir Blender
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "blender_addon"))

import protocol  # noqa: E402
import math_utils  # noqa: E402


class TestProtocol(unittest.TestCase):
    def test_packet_size_is_exact_52_bytes(self) -> None:
        self.assertEqual(protocol.PACKET_FORMAT, "<4sBBHId3f4ff")
        self.assertEqual(struct.calcsize(protocol.PACKET_FORMAT), 52)
        self.assertEqual(protocol.PACKET_SIZE, 52)

    def test_round_trip_pack_and_parse(self) -> None:
        flags = protocol.FLAG_REC | protocol.FLAG_CLUTCH
        raw = protocol.pack_packet(
            seq=42,
            timestamp=123.456789,
            px=1.25,
            py=-0.5,
            pz=-3.75,
            qx=0.0,
            qy=0.70710677,
            qz=0.0,
            qw=0.70710677,
            flags=flags,
            focal_mm=35.0,
        )
        self.assertEqual(len(raw), 52)

        pkt = protocol.parse_packet(raw)
        self.assertIsNotNone(pkt)
        assert pkt is not None
        self.assertEqual(pkt.magic, b"BCAM")
        self.assertEqual(pkt.version, 1)
        self.assertEqual(pkt.flags, flags)
        self.assertEqual(pkt.reserved, 0)
        self.assertEqual(pkt.seq, 42)
        self.assertAlmostEqual(pkt.timestamp, 123.456789, places=6)
        self.assertAlmostEqual(pkt.px, 1.25, places=5)
        self.assertAlmostEqual(pkt.py, -0.5, places=5)
        self.assertAlmostEqual(pkt.pz, -3.75, places=5)
        self.assertAlmostEqual(pkt.qy, 0.70710677, places=5)
        self.assertAlmostEqual(pkt.qw, 0.70710677, places=5)
        self.assertAlmostEqual(pkt.focal_mm, 35.0, places=5)
        self.assertTrue(pkt.is_recording)
        self.assertTrue(pkt.is_clutch)
        self.assertFalse(pkt.is_recenter)

    def test_rejects_invalid_packets(self) -> None:
        self.assertIsNone(protocol.parse_packet(b"short"))
        self.assertIsNone(protocol.parse_packet(b"\x00" * 53))

        bad_magic = protocol.pack_packet(1, 0.0, 0, 0, 0, 0, 0, 0, 1, magic=b"XXXX")
        self.assertIsNone(protocol.parse_packet(bad_magic))

        bad_ver = protocol.pack_packet(1, 0.0, 0, 0, 0, 0, 0, 0, 1, version=2)
        self.assertIsNone(protocol.parse_packet(bad_ver))

        nan_pkt = protocol.pack_packet(1, 0.0, float("nan"), 0, 0, 0, 0, 0, 1)
        self.assertIsNone(protocol.parse_packet(nan_pkt))

        inf_pkt = protocol.pack_packet(1, 0.0, 0, 0, float("inf"), 0, 0, 0, 1)
        self.assertIsNone(protocol.parse_packet(inf_pkt))

    def test_sequence_tracker(self) -> None:
        tracker = protocol.SequenceTracker()
        self.assertTrue(tracker.accept(10))
        self.assertFalse(tracker.accept(10))  # duplicado
        self.assertFalse(tracker.accept(9))   # atrasado
        self.assertTrue(tracker.accept(11))

        wrap_tracker = protocol.SequenceTracker()
        self.assertTrue(wrap_tracker.accept(0xFFFFFFFE))
        self.assertTrue(wrap_tracker.accept(0xFFFFFFFF))
        self.assertTrue(wrap_tracker.accept(0))    # wrap-around uint32
        self.assertFalse(wrap_tracker.accept(0xFFFFFFFF))


class TestMathUtils(unittest.TestCase):
    def test_position_conversion_y_up_to_z_up(self) -> None:
        # ARKit +X (derecha) -> Blender +X
        v = math_utils.arkit_pos_to_blender(2.0, 0.0, 0.0)
        self.assertAlmostEqual(v.x, 2.0)
        self.assertAlmostEqual(v.y, 0.0)
        self.assertAlmostEqual(v.z, 0.0)

        # ARKit +Y (arriba) -> Blender +Z
        v = math_utils.arkit_pos_to_blender(0.0, 3.0, 0.0)
        self.assertAlmostEqual(v.x, 0.0)
        self.assertAlmostEqual(v.y, 0.0)
        self.assertAlmostEqual(v.z, 3.0)

        # ARKit -Z (adelante) -> Blender +Y
        v = math_utils.arkit_pos_to_blender(0.0, 0.0, -4.0)
        self.assertAlmostEqual(v.x, 0.0)
        self.assertAlmostEqual(v.y, 4.0)
        self.assertAlmostEqual(v.z, 0.0)

    def test_rotation_conversion_landscape_identity(self) -> None:
        # Con cuaternión identidad en ARKit, la cámara mira hacia -Z en local.
        # Tras +90° en X: el eje local -Z pasa a apuntar hacia +Y mundial en Blender.
        q_bl = math_utils.arkit_quat_to_blender(
            0.0, 0.0, 0.0, 1.0, orientation=math_utils.ORIENTATION_LANDSCAPE
        )
        forward = q_bl @ math_utils.Vector((0.0, 0.0, -1.0))
        up = q_bl @ math_utils.Vector((0.0, 1.0, 0.0))
        self.assertAlmostEqual(forward.x, 0.0, places=5)
        self.assertAlmostEqual(forward.y, 1.0, places=5)
        self.assertAlmostEqual(forward.z, 0.0, places=5)
        self.assertAlmostEqual(up.x, 0.0, places=5)
        self.assertAlmostEqual(up.y, 0.0, places=5)
        self.assertAlmostEqual(up.z, 1.0, places=5)

    def test_portrait_adds_minus_90_deg_around_local_z(self) -> None:
        q_land = math_utils.arkit_quat_to_blender(
            0.0, 0.0, 0.0, 1.0, orientation=math_utils.ORIENTATION_LANDSCAPE
        )
        q_port = math_utils.arkit_quat_to_blender(
            0.0, 0.0, 0.0, 1.0, orientation=math_utils.ORIENTATION_PORTRAIT
        )
        expected = (q_land @ math_utils.Quaternion((0.0, 0.0, 1.0), -math.pi / 2.0)).normalized()
        self.assertAlmostEqual(abs(q_port.dot(expected)), 1.0, places=5)

    def test_clutch_no_teleportation(self) -> None:
        solver = math_utils.VCamSolver()
        cam_pos = math_utils.Vector((1.0, 2.0, 1.5))
        cam_rot = math_utils.arkit_quat_to_blender(0.0, 0.0, 0.0, 1.0)

        # Enganchar Clutch en origen del teléfono
        p0, _, moved = solver.update(
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0,
            cam_pos=cam_pos, cam_rot=cam_rot, clutch_active=True, movement_scale=2.0
        )
        self.assertTrue(moved)
        self.assertAlmostEqual(p0.x, 1.0, places=5)
        self.assertAlmostEqual(p0.y, 2.0, places=5)

        # Caminar 1 m adelante en ARKit (-Z => +Y Blender) con scale=2 => +2 m en Y
        p1, _, moved = solver.update(
            0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0,
            cam_pos=p0, cam_rot=cam_rot, clutch_active=True, movement_scale=2.0
        )
        self.assertTrue(moved)
        self.assertAlmostEqual(p1.y, 4.0, places=5)

        # Soltar Clutch y retroceder físicamente al origen (z=0): la cámara se congela en Y=4.0
        p2, _, moved = solver.update(
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0,
            cam_pos=p1, cam_rot=cam_rot, clutch_active=False, movement_scale=2.0
        )
        self.assertFalse(moved)
        self.assertAlmostEqual(p2.y, 4.0, places=5)

        # Volver a presionar Clutch en z=0: NO teletransporta, permanece en Y=4.0
        p3, _, moved = solver.update(
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0,
            cam_pos=p2, cam_rot=cam_rot, clutch_active=True, movement_scale=2.0
        )
        self.assertTrue(moved)
        self.assertAlmostEqual(p3.y, 4.0, places=5)

        # Avanzar otros 0.5 m (-Z) con scale=2 => +1.0 m => Y=5.0
        p4, _, moved = solver.update(
            0.0, 0.0, -0.5, 0.0, 0.0, 0.0, 1.0,
            cam_pos=p3, cam_rot=cam_rot, clutch_active=True, movement_scale=2.0
        )
        self.assertTrue(moved)
        self.assertAlmostEqual(p4.y, 5.0, places=5)

    def test_shortest_slerp_avoids_long_arc(self) -> None:
        q_a = math_utils.Quaternion((0.0, 0.0, 1.0), 0.1).normalized()
        q_b = (-math_utils.Quaternion((0.0, 0.0, 1.0), 0.2).normalized())
        self.assertLess(q_a.dot(q_b), 0.0)
        mid = math_utils.shortest_slerp(q_a, q_b, 0.5)
        expected = math_utils.Quaternion((0.0, 0.0, 1.0), 0.15).normalized()
        self.assertAlmostEqual(abs(mid.dot(expected)), 1.0, places=5)

    def test_smoothing_alpha_bounds(self) -> None:
        self.assertAlmostEqual(math_utils.smoothing_to_alpha(0.0, 1 / 60), 1.0)
        a_fast = math_utils.smoothing_to_alpha(0.2, 1 / 60)
        a_slow = math_utils.smoothing_to_alpha(0.9, 1 / 60)
        self.assertGreater(a_fast, a_slow)
        self.assertGreater(a_slow, 0.0)


class TestUDPServer(unittest.TestCase):
    def test_loopback_receive_and_ordering(self) -> None:
        import socket
        import time
        import udp_server  # noqa: E402

        server = udp_server.UDPVCamServer(host="127.0.0.1", port=0)
        server.start()
        try:
            assert server._sock is not None
            port = server._sock.getsockname()[1]
            tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                # Paquete inválido (ignorado)
                tx.sendto(b"garbage", ("127.0.0.1", port))
                # Paquete seq=5
                tx.sendto(
                    protocol.pack_packet(5, 1.0, 1.0, 2.0, 3.0, 0, 0, 0, 1, flags=protocol.FLAG_CLUTCH),
                    ("127.0.0.1", port),
                )
                # Paquete atrasado seq=3 (ignorado)
                tx.sendto(
                    protocol.pack_packet(3, 0.5, 9.0, 9.0, 9.0, 0, 0, 0, 1, flags=0),
                    ("127.0.0.1", port),
                )
                deadline = time.monotonic() + 1.0
                pkt = None
                while time.monotonic() < deadline:
                    pkt, _hz, _age, count = server.get_snapshot()
                    if pkt is not None:
                        break
                    time.sleep(0.01)
                self.assertIsNotNone(pkt)
                assert pkt is not None
                self.assertEqual(pkt.seq, 5)
                self.assertAlmostEqual(pkt.px, 1.0, places=5)
                self.assertEqual(count, 1)
                self.assertTrue(pkt.is_clutch)
            finally:
                tx.close()
        finally:
            server.stop()


class TestExtensions(unittest.TestCase):
    def test_play_toggle_flag(self) -> None:
        raw = protocol.pack_packet(
            1, 0.0, 0, 0, 0, 0, 0, 0, 1, flags=protocol.FLAG_PLAY_TOGGLE
        )
        pkt = protocol.parse_packet(raw)
        assert pkt is not None
        self.assertTrue(pkt.is_play_toggle)
        self.assertFalse(pkt.is_recording)

    def test_beacon_round_trip(self) -> None:
        raw = protocol.format_beacon(9000, "DESKTOP-BLENDER")
        parsed = protocol.parse_beacon(raw)
        self.assertEqual(parsed, (9000, "DESKTOP-BLENDER"))
        self.assertIsNone(protocol.parse_beacon(b"INVALID|1|9000|host"))
        self.assertIsNone(protocol.parse_beacon(b"BCAM_BEACON|1|80|host"))

    def test_axis_locks(self) -> None:
        solver = math_utils.VCamSolver()
        cam_pos = math_utils.Vector((1.0, 2.0, 3.0))
        cam_rot = math_utils.arkit_quat_to_blender(0.0, 0.0, 0.0, 1.0)
        solver.update(
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0,
            cam_pos=cam_pos, cam_rot=cam_rot, clutch_active=True,
        )
        # Mover en los 3 ejes y rotar, pero bloquear X, Z y rotación
        q_rot = math_utils.Quaternion((0.0, 1.0, 0.0), math.pi / 4.0)
        p, r, moved = solver.update(
            2.0, 5.0, -4.0, q_rot.x, q_rot.y, q_rot.z, q_rot.w,
            cam_pos=cam_pos, cam_rot=cam_rot, clutch_active=True,
            lock_x=True, lock_z=True, lock_rot=True,
        )
        self.assertTrue(moved)
        self.assertAlmostEqual(p.x, 1.0, places=5)  # bloqueado
        self.assertAlmostEqual(p.y, 6.0, places=5)  # libre (-(-4) = +4)
        self.assertAlmostEqual(p.z, 3.0, places=5)  # bloqueado
        self.assertAlmostEqual(abs(r.dot(cam_rot)), 1.0, places=5)  # bloqueado


if __name__ == "__main__":
    unittest.main()
