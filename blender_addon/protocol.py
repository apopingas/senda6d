"""Protocolo binario UDP de 52 bytes exactos para Cámara Virtual 6DOF.

Formato Little-Endian: <4sBBHId3f4ff
  magic     (4s, 4 B)  : Firma fija b'BCAM'
  version   (B,  1 B)  : Versión del protocolo (1)
  flags     (B,  1 B)  : bit0=REC (0x01), bit1=Clutch (0x02), bit2=Recenter (0x04)
  reserved  (H,  2 B)  : Relleno de alineación en 0
  seq       (I,  4 B)  : Número de secuencia incremental
  timestamp (d,  8 B)  : Tiempo monotónico en segundos
  px,py,pz  (3f, 12 B) : Posición mundial del iPhone en metros (ARKit Y-up)
  qx,qy,qz,qw (4f, 16 B) : Rotación en cuaternión (x, y, z, w) en ARKit Y-up
  focal_mm  (f,  4 B)  : Reservado para lente opcional (0.0)
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import struct
from typing import Optional

PACKET_FORMAT = "<4sBBHId3f4ff"
PACKET_STRUCT = struct.Struct(PACKET_FORMAT)
PACKET_SIZE = PACKET_STRUCT.size  # 52 bytes exactos

MAGIC = b"BCAM"
PROTOCOL_VERSION = 1
DEFAULT_PORT = 9000
DISCOVERY_PORT = 9001
DISCOVERY_REQUEST = b"BCAM_DISCOVER"
DISCOVERY_PREFIX = b"BCAM_BEACON"

FLAG_REC = 0x01
FLAG_CLUTCH = 0x02
FLAG_RECENTER = 0x04
FLAG_PLAY_TOGGLE = 0x08

assert PACKET_SIZE == 52, f"El paquete debe medir exactamente 52 bytes, no {PACKET_SIZE}"


@dataclass(frozen=True, slots=True)
class VCamPacket:
    """Paquete decodificado de telemetría 6DOF."""

    magic: bytes
    version: int
    flags: int
    reserved: int
    seq: int
    timestamp: float
    px: float
    py: float
    pz: float
    qx: float
    qy: float
    qz: float
    qw: float
    focal_mm: float = 0.0

    @property
    def is_recording(self) -> bool:
        return bool(self.flags & FLAG_REC)

    @property
    def is_clutch(self) -> bool:
        return bool(self.flags & FLAG_CLUTCH)

    @property
    def is_recenter(self) -> bool:
        return bool(self.flags & FLAG_RECENTER)

    @property
    def is_play_toggle(self) -> bool:
        return bool(self.flags & FLAG_PLAY_TOGGLE)

    @property
    def position(self) -> tuple[float, float, float]:
        return (self.px, self.py, self.pz)

    @property
    def quaternion_xyzw(self) -> tuple[float, float, float, float]:
        return (self.qx, self.qy, self.qz, self.qw)

    @property
    def quaternion_wxyz(self) -> tuple[float, float, float, float]:
        return (self.qw, self.qx, self.qy, self.qz)


def _all_finite(*values: float) -> bool:
    return all(math.isfinite(v) for v in values)


def pack_packet(
    seq: int,
    timestamp: float,
    px: float,
    py: float,
    pz: float,
    qx: float,
    qy: float,
    qz: float,
    qw: float,
    flags: int = 0,
    focal_mm: float = 0.0,
    version: int = PROTOCOL_VERSION,
    magic: bytes = MAGIC,
    reserved: int = 0,
) -> bytes:
    """Serializa una muestra 6DOF en exactamente 52 bytes Little-Endian."""
    return PACKET_STRUCT.pack(
        magic,
        version & 0xFF,
        flags & 0xFF,
        reserved & 0xFFFF,
        seq & 0xFFFFFFFF,
        float(timestamp),
        float(px),
        float(py),
        float(pz),
        float(qx),
        float(qy),
        float(qz),
        float(qw),
        float(focal_mm),
    )


def parse_packet(data: bytes) -> Optional[VCamPacket]:
    """Parsea y valida un datagrama UDP de 52 bytes.

    Devuelve None si la longitud, firma, versión o valores numéricos son inválidos.
    """
    if len(data) != PACKET_SIZE:
        return None

    (
        magic,
        version,
        flags,
        reserved,
        seq,
        timestamp,
        px,
        py,
        pz,
        qx,
        qy,
        qz,
        qw,
        focal_mm,
    ) = PACKET_STRUCT.unpack(data)

    if magic != MAGIC or version != PROTOCOL_VERSION:
        return None

    if not _all_finite(timestamp, px, py, pz, qx, qy, qz, qw, focal_mm):
        return None

    return VCamPacket(
        magic=magic,
        version=version,
        flags=flags,
        reserved=reserved,
        seq=seq,
        timestamp=timestamp,
        px=px,
        py=py,
        pz=pz,
        qx=qx,
        qy=qy,
        qz=qz,
        qw=qw,
        focal_mm=focal_mm,
    )


class SequenceTracker:
    """Descarta paquetes duplicados o atrasados usando aritmética modular uint32."""

    __slots__ = ("_last_seq",)

    def __init__(self) -> None:
        self._last_seq: Optional[int] = None

    def reset(self) -> None:
        self._last_seq = None

    def accept(self, seq: int) -> bool:
        seq &= 0xFFFFFFFF
        if self._last_seq is None:
            self._last_seq = seq
            return True
        delta = (seq - self._last_seq) & 0xFFFFFFFF
        # Aceptar únicamente si seq es estrictamente posterior (en la mitad positiva del rango uint32)
        if 0 < delta < 0x80000000:
            self._last_seq = seq
            return True
        return False


def format_beacon(port: int, hostname: str) -> bytes:
    """Genera un beacon compacto para auto-descubrimiento en red local."""
    safe_host = hostname.replace("|", "_").strip()[:48] or "blender"
    return f"{DISCOVERY_PREFIX.decode('ascii')}|{PROTOCOL_VERSION}|{int(port)}|{safe_host}".encode("utf-8")


def parse_beacon(data: bytes) -> Optional[tuple[int, str]]:
    """Parsea una respuesta BCAM_BEACON|version|port|hostname -> (port, hostname)."""
    try:
        text = data.decode("utf-8").strip()
    except UnicodeDecodeError:
        return None
    parts = text.split("|", 3)
    if len(parts) < 4 or parts[0].encode("ascii", "ignore") != DISCOVERY_PREFIX:
        return None
    try:
        version = int(parts[1])
        port = int(parts[2])
    except ValueError:
        return None
    if version != PROTOCOL_VERSION or not (1024 <= port <= 65535):
        return None
    return (port, parts[3])
