from spectator.meter import Meter
from spectator.meter.meter_id import MeterId
from spectator.writer.new_writer import WriterUnion


class Counter(Meter):
    """The value is the number of increments that have occurred since the last time it was
    recorded. The value will be reported to the Atlas backend as a rate-per-second."""

    def __init__(self, meter_id: MeterId, writer: WriterUnion | None = None) -> None:
        super().__init__(meter_id, writer, "c")

    def increment(self, delta: int | float = 1) -> None:
        if delta > 0:
            self._writer.write(f"{self._line_prefix}{delta}")
