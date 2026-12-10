from spectator.meter import Meter
from spectator.meter.meter_id import MeterId
from spectator.writer.new_writer import WriterUnion


class Timer(Meter):
    """The value is the number of seconds that have elapsed for an event."""

    def __init__(self, meter_id: MeterId, writer: WriterUnion | None = None) -> None:
        super().__init__(meter_id, writer, "t")

    def record(self, seconds: float) -> None:
        if seconds >= 0:
            self._writer.write(f"{self._line_prefix}{seconds}")
