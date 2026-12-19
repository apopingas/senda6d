"""Servidor UDP en hilo daemon seguro para Blender.

- Nunca toca ``bpy`` desde el hilo secundario.
- Mantiene únicamente el paquete más reciente protegido por ``threading.Lock``.
- Calcula los Hz recibidos con una ventana deslizante de 1 segundo.
"""

from __future__ import annotations

from collections import deque
import socket
import threading
import time
from typing import Optional

try:
    from .protocol import (
        DEFAULT_PORT,
        DISCOVERY_PORT,
        DISCOVERY_REQUEST,
        PACKET_SIZE,
        SequenceTracker,
        VCamPacket,
        format_beacon,
        parse_packet,
    )
except ImportError:
    from protocol import (  # type: ignore[no-redef]
        DEFAULT_PORT,
        DISCOVERY_PORT,
        DISCOVERY_REQUEST,
        PACKET_SIZE,
        SequenceTracker,
        VCamPacket,
        format_beacon,
        parse_packet,
    )


def get_local_lan_ip() -> str:
    """Detecta la IP LAN local del PC sin enviar tráfico externo."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    finally:
        sock.close()

    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip:
            return ip
    except OSError:
        pass
    return "127.0.0.1"


class UDPVCamServer:
    """Receptor UDP no bloqueante que expone siempre el último paquete válido."""

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = DEFAULT_PORT,
        enable_discovery: bool = True,
        discovery_port: int = DISCOVERY_PORT,
    ) -> None:
        self.host = host
        self.port = int(port)
        self.enable_discovery = enable_discovery
        self.discovery_port = int(discovery_port)

        self._sock: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None
        self._disc_sock: Optional[socket.socket] = None
        self._disc_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

        self._latest_packet: Optional[VCamPacket] = None
        self._latest_recv_time: float = 0.0
        self._packet_count: int = 0
        self._invalid_count: int = 0
        self._rx_times: deque[float] = deque(maxlen=240)
        self._seq_tracker = SequenceTracker()
        self._last_error: str = ""

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def last_error(self) -> str:
        with self._lock:
            return self._last_error

    @property
    def packet_count(self) -> int:
        with self._lock:
            return self._packet_count

    def start(self, port: Optional[int] = None) -> None:
        """Inicia el hilo daemon de escucha UDP (y beacon de descubrimiento LAN)."""
        if self.is_running:
            return
        if port is not None:
            self.port = int(port)

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)
        except OSError:
            pass
        sock.bind((self.host, self.port))
        sock.settimeout(0.2)

        with self._lock:
            self._latest_packet = None
            self._latest_recv_time = 0.0
            self._packet_count = 0
            self._invalid_count = 0
            self._rx_times.clear()
            self._seq_tracker.reset()
            self._last_error = ""

        self._sock = sock
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._recv_loop,
            name="VCam6DOF-UDP",
            daemon=True,
        )
        self._thread.start()

        if self.enable_discovery:
            self._start_discovery_thread()

    def _start_discovery_thread(self) -> None:
        try:
            disc = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            disc.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            disc.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            disc.bind((self.host, self.discovery_port))
            disc.settimeout(0.5)
        except OSError:
            return

        self._disc_sock = disc
        self._disc_thread = threading.Thread(
            target=self._discovery_loop,
            name="VCam6DOF-Discovery",
            daemon=True,
        )
        self._disc_thread.start()

    def _discovery_loop(self) -> None:
        disc = self._disc_sock
        if disc is None:
            return
        beacon = format_beacon(self.port, socket.gethostname())
        next_broadcast = 0.0

        while not self._stop_event.is_set():
            now = time.monotonic()
            if now >= next_broadcast:
                next_broadcast = now + 1.5
                try:
                    disc.sendto(beacon, ("255.255.255.255", self.discovery_port))
                except OSError:
                    pass

            try:
                data, addr = disc.recvfrom(128)
            except socket.timeout:
                continue
            except OSError:
                break

            if data.strip() == DISCOVERY_REQUEST:
                try:
                    disc.sendto(beacon, addr)
                except OSError:
                    pass

    def stop(self) -> None:
        """Detiene los hilos daemon y libera los sockets UDP."""
        self._stop_event.set()
        for attr_sock, attr_thread in (("_sock", "_thread"), ("_disc_sock", "_disc_thread")):
            sock = getattr(self, attr_sock)
            setattr(self, attr_sock, None)
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
            thread = getattr(self, attr_thread)
            setattr(self, attr_thread, None)
            if thread is not None and thread.is_alive():
                thread.join(timeout=1.0)

    def _recv_loop(self) -> None:
        sock = self._sock
        if sock is None:
            return

        while not self._stop_event.is_set():
            try:
                data, _addr = sock.recvfrom(max(PACKET_SIZE * 2, 256))
            except socket.timeout:
                continue
            except OSError as exc:
                if not self._stop_event.is_set():
                    with self._lock:
                        self._last_error = str(exc)
                break

            packet = parse_packet(data)
            if packet is None:
                with self._lock:
                    self._invalid_count += 1
                continue

            now = time.monotonic()
            with self._lock:
                if not self._seq_tracker.accept(packet.seq):
                    continue
                self._latest_packet = packet
                self._latest_recv_time = now
                self._packet_count += 1
                self._rx_times.append(now)

    def get_snapshot(self) -> tuple[Optional[VCamPacket], float, float, int]:
        """Devuelve ``(latest_packet, received_hz, age_seconds, total_packets)``."""
        now = time.monotonic()
        cutoff = now - 1.0
        with self._lock:
            while self._rx_times and self._rx_times[0] < cutoff:
                self._rx_times.popleft()
            hz = float(len(self._rx_times))
            pkt = self._latest_packet
            age = (now - self._latest_recv_time) if self._latest_recv_time > 0.0 else float("inf")
            count = self._packet_count
        return pkt, hz, age, count
