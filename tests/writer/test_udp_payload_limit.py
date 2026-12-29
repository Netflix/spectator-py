import socket
import unittest
from contextlib import closing
from unittest.mock import patch

from spectator import Config, SocketWriter


class UdpPayloadLimitTest(unittest.TestCase):
    def _send(self, lines: list[str], size: int) -> list[bytes]:
        with closing(socket.socket(socket.AF_INET, socket.SOCK_DGRAM)) as receiver:
            receiver.bind(("127.0.0.1", 0))
            receiver.settimeout(0.2)
            _, port = receiver.getsockname()
            writer = SocketWriter(Config(f"udp://127.0.0.1:{port}", buffer_size=size))
            with patch.object(writer._logger, "error"), closing(writer):
                for line in lines:
                    writer.write(line)
            packets = []
            while True:
                try:
                    packets.append(receiver.recv(65535))
                except TimeoutError:
                    return packets

    def test_crossing_udp_limit_does_not_drop_valid_lines(self) -> None:
        lines = ["a" * 33000, "b" * 33000]
        self.assertEqual([line.encode() for line in lines], self._send(lines, 65500))

    def test_close_flush_respects_udp_limit(self) -> None:
        lines = ["a" * 33000, "b" * 33000]
        self.assertEqual([line.encode() for line in lines], self._send(lines, 100000))

    def test_oversized_single_line_does_not_drop_other_lines(self) -> None:
        self.assertEqual(
            [b"first", b"last"], self._send(["first", "x" * 65508, "last"], 65500)
        )

    def test_limit_counts_utf8_and_separator_bytes(self) -> None:
        lines = ["é" * 32753, "a"]  # 65,508 total bytes including newline
        self.assertEqual([line.encode() for line in lines], self._send(lines, 65507))

    def test_existing_small_batch_is_not_split(self) -> None:
        self.assertEqual([b"foo\nbar"], self._send(["foo", "bar"], 5))

    def test_exact_ipv4_limit_is_not_split(self) -> None:
        lines = ["a" * 33000, "b" * 32506]
        self.assertEqual(["\n".join(lines).encode()], self._send(lines, 65507))
