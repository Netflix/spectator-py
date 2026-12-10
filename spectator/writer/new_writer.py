from typing import TypeAlias

from spectator.config import Config
from spectator.writer.file_writer import FileWriter
from spectator.writer.memory_writer import MemoryWriter
from spectator.writer.noop_writer import NoopWriter
from spectator.writer.socket_writer import SocketWriter

WriterUnion: TypeAlias = FileWriter | MemoryWriter | NoopWriter | SocketWriter

# default spectatord addresses for the bare "udp" and "unix" locations
_DEFAULT_LOCATIONS = {
    "udp": "udp://127.0.0.1:1234",
    "unix": "unix:///run/spectatord/spectatord.unix",
}


def new_writer(config: Config) -> WriterUnion:
    """Create a new Writer based on an output location.

    The bare `udp` and `unix` locations are expanded to the default spectatord addresses by
    updating `config.location` in place. Raises `ValueError` for an unsupported location.
    """

    if config.location in _DEFAULT_LOCATIONS:
        config.location = _DEFAULT_LOCATIONS[config.location]

    location = config.location
    if location == "none":
        return NoopWriter(config)
    if location == "memory":
        return MemoryWriter()
    if location in ("stderr", "stdout") or location.startswith("file://"):
        return FileWriter(config)
    if location.startswith(("udp://", "unix://")):
        return SocketWriter(config)
    raise ValueError(f"unsupported Writer location: {location}")
