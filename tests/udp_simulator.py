#!/usr/bin/env python3
"""Emulador 6DOF a 60 Hz en Python para verificar el add-on de Blender sin iPhone.

Uso:
    python3 tests/udp_simulator.py
    python3 tests/udp_simulator.py --host 127.0.0.1 --port 9000 --hz 60 --duration 15
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
import socket
import sys
import time

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "blender_addon"))

import protocol  # noqa: E402


def _euler_yxz_to_quat_xyzw(yaw: float, pitch: float, roll: float) -> tuple[float, float, float, float]:
    """Convierte ángulos Euler Y-X-Z (ARKit Y-up) a cuaternión (x, y, z, w)."""
    cy = math.cos(yaw * 0.5)
    sy = math.sin(yaw * 0.5)
    cp = math.cos(pitch * 0.5)
    sp = math.sin(pitch * 0.5)
    cr = math.cos(roll * 0.5)
    sr = math.sin(roll * 0.5)

    w = cy * cp * cr + sy * sp * sr
    x = cy * sp * cr + sy * cp * sr
    y = sy * cp * cr - cy * sp * sr
    z = cy * cp * sr - sy * sp * cr
    return (x, y, z, w)


def run_simulator(
    host: str,
    port: int,
    hz: float,
    duration: float,
    radius: float,
    record: bool,
    simulate_clutch_pause: bool,
    focal_mm: float = 0.0,
) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    target = (host, port)
    interval = 1.0 / max(1.0, hz)
    seq = 0
    start = time.monotonic()

    print(f"Enviando paquetes UDP 6DOF (52 bytes) a {host}:{port} @ {hz:.0f} Hz...")
    print("Pulsa Ctrl+C para detener.")

    try:
        while True:
            now = time.monotonic()
            t = now - start
            if duration > 0.0 and t >= duration:
                break

            # Trayectoria en ocho suave en el sistema ARKit (Y-up, -Z adelante)
            px = math.sin(t * 0.7) * radius
            py = math.sin(t * 1.1) * (radius * 0.25)
            pz = -math.sin(t * 1.4) * (radius * 0.5)

            yaw = math.sin(t * 0.5) * 0.35
            pitch = math.cos(t * 0.6) * 0.15
            roll = math.sin(t * 0.4) * 0.05
            qx, qy, qz, qw = _euler_yxz_to_quat_xyzw(yaw, pitch, roll)

            flags = 0
            if record:
                flags |= protocol.FLAG_REC
            # Por defecto Clutch activo; si se activa --clutch-cycle, suelta 2 s cada 8 s
            clutch_on = True
            if simulate_clutch_pause and (t % 8.0) >= 6.0:
                clutch_on = False
            if clutch_on:
                flags |= protocol.FLAG_CLUTCH

            pkt = protocol.pack_packet(
                seq=seq,
                timestamp=t,
                px=px,
                py=py,
                pz=pz,
                qx=qx,
                qy=qy,
                qz=qz,
                qw=qw,
                flags=flags,
                focal_mm=focal_mm,
            )
            sock.sendto(pkt, target)
            seq = (seq + 1) & 0xFFFFFFFF

            next_tick = start + seq * interval
            sleep_time = next_tick - time.monotonic()
            if sleep_time > 0.0:
                time.sleep(sleep_time)
    except KeyboardInterrupt:
        print("\nSimulador detenido.")
    finally:
        sock.close()
        print(f"Total de paquetes enviados: {seq}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Emulador UDP 6DOF a 60 Hz para Blender")
    parser.add_argument("--host", default="127.0.0.1", help="IP del PC con Blender")
    parser.add_argument("--port", type=int, default=protocol.DEFAULT_PORT, help="Puerto UDP (por defecto 9000)")
    parser.add_argument("--hz", type=float, default=60.0, help="Frecuencia de envío en Hz (30 o 60)")
    parser.add_argument("--duration", type=float, default=0.0, help="Duración en segundos (0 = infinito)")
    parser.add_argument("--radius", type=float, default=0.8, help="Amplitud del movimiento en metros")
    parser.add_argument("--rec", action="store_true", help="Activar flag REC (bit 0)")
    parser.add_argument(
        "--clutch-cycle",
        action="store_true",
        help="Soltar Clutch 2 segundos cada 8 segundos para probar anclaje sin saltos",
    )
    parser.add_argument(
        "--focal",
        type=float,
        default=0.0,
        help="Distancia focal en mm para enviar en focal_mm (0 = sin cambio)",
    )
    args = parser.parse_args()
    run_simulator(
        host=args.host,
        port=args.port,
        hz=args.hz,
        duration=args.duration,
        radius=args.radius,
        record=args.rec,
        simulate_clutch_pause=args.clutch_cycle,
        focal_mm=args.focal,
    )


if __name__ == "__main__":
    main()
