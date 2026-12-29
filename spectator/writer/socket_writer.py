import socket
import threading
import time
from ipaddress import IPv6Address, ip_address
from typing import TypeAlias
from urllib.parse import urlparse

from spectator.config import Config
from spectator.writer import Writer
from spectator.writer.line_buffer import LineBuffer

InetFamily: TypeAlias = tuple[str | None, int | None]
UnixFamily: TypeAlias = str
SocketAddress: TypeAlias = InetFamily | UnixFamily


class SocketWriter(Writer):
    """Writer that outputs data to either a UDP socket or a Unix Domain socket."""

    def __init__(self, config: Config) -> None:
        super().__init__()

        if config.is_global:
            self._logger.debug(
                "initialize GlobalRegistry SocketWriter to %s (buffer_size=%s)",
                config.location,
                config.buffer_size,
            )
        else:
            self._logger.info(
                "initialize SocketWriter to %s (buffer_size=%s)",
                config.location,
                config.buffer_size,
            )

        self._buffer: LineBuffer | None = (
            LineBuffer(config.buffer_size) if config.buffer_size > 0 else None
        )
        # reentrant, so that close() called from a signal handler cannot deadlock when the
        # interrupted code on the same thread already holds the lock in _write_buffer
        self._lock = threading.RLock()
        self._sock: socket.socket | None = None
        self._closed = False

        if config.location.startswith("udp://"):
            self._init_udp(config.location)
        else:
            self._init_unix(config.location)

        if self._buffer is not None:
            self._thread = threading.Thread(target=self._background_flush, daemon=True)
            self._logger.info("start SocketWriter background flush, every 5 seconds")
            self._thread.start()

    def _init_udp(self, location: str):
        parsed = urlparse(location)
        self._address: SocketAddress = (parsed.hostname, parsed.port)
        try:
            if (
                self._address[0] is not None
                and type(ip_address(self._address[0])) is IPv6Address
            ):
                self._family = socket.AF_INET6
            else:
                self._family = socket.AF_INET
        except ValueError:
            # anything that does not appear to be an IPv4 or IPv6 address (i.e. hostnames)
            self._family = socket.AF_INET

    def _init_unix(self, location: str):
        self._address = urlparse(location).path
        self._family = socket.AF_UNIX

    def _flush_buffer(self, sock: socket.socket) -> None:
        if self._buffer is None:
            return
        payload = self._buffer.flush().encode("utf-8")
        # Keep each UDP datagram within the protocol's normal maximum payload.
        # The configured flush threshold may be exceeded by the final line.
        if self._family not in (socket.AF_INET, socket.AF_INET6):
            sock.sendto(payload, self._address)
            return
        # Use the conservative IPv4 maximum for IPv6 too, including
        # IPv4-mapped IPv6 destinations.
        max_payload = 65507  # 65535 - IPv4 header (20) - UDP header (8)
        if len(payload) <= max_payload:
            sock.sendto(payload, self._address)
            return

        # Never split a protocol line across datagrams. Drop an individually
        # oversized line, but preserve the other lines in the same batch.
        lines: list[bytes] = []
        size = 0
        for line in payload.split(b"\n"):
            if len(line) > max_payload:
                self._logger.error("UDP metric line exceeds maximum datagram payload")
                continue
            added = len(line) + bool(lines)
            if lines and size + added > max_payload:
                sock.sendto(b"\n".join(lines), self._address)
                lines = []
                size = 0
                added = len(line)
            lines.append(line)
            size += added
        if lines:
            sock.sendto(b"\n".join(lines), self._address)

    def _background_flush(self) -> None:
        while not self._closed:
            time.sleep(5)
            if self._buffer is None or self._sock is None:
                continue
            if len(self._buffer) > 0:
                with self._lock:
                    if self._sock is None:
                        continue
                    try:
                        self._flush_buffer(self._sock)
                    except OSError:
                        self._logger.error(
                            "failed to write buffer from background flush"
                        )

    def _acquire_socket(self) -> None:
        # lazily instantiate the socket, in a thread-safe manner. this is necessary, because
        # the legacy GlobalRegistry will configure a SocketWriter (udp) upon `import spectator`.
        if self._sock is None and not self._closed:
            try:
                with self._lock:
                    if self._sock is None and not self._closed:
                        self._sock = socket.socket(
                            family=self._family, type=socket.SOCK_DGRAM
                        )
            except Exception as e:
                self._logger.error("exception during socket acquire: %s", e)

    def _write_buffer(self, line: str) -> None:
        if self._buffer is None or self._sock is None:
            return
        with self._lock:
            sock = self._sock
            if sock is None:
                return
            if self._buffer.append(line):
                try:
                    self._flush_buffer(sock)
                except OSError:
                    self._logger.error(
                        "failed to write buffer, including line=%s", line
                    )

    def _write_socket(self, line: str) -> None:
        sock = self._sock
        if sock is None:
            return
        try:
            sock.sendto(bytes(line, encoding="utf-8"), self._address)
        except OSError:
            self._logger.error("failed to write line=%s", line)

    def write(self, line: str) -> None:
        self._logger.debug("write line=%s", line)
        self._acquire_socket()

        if self._buffer is not None:
            self._write_buffer(line)
        else:
            self._write_socket(line)

    def close(self) -> None:
        with self._lock:
            self._closed = True
            sock, self._sock = self._sock, None
            if sock is None:
                return
            try:
                if self._buffer is not None and len(self._buffer) > 0:
                    self._flush_buffer(sock)
            except OSError:
                self._logger.error("failed to write buffer on close")
            finally:
                sock.close()
