from spectator.meter import Meter
from spectator.meter.meter_id import MeterId
from spectator.writer.new_writer import WriterUnion


class MaxGauge(Meter):
    """The value is a number that was sampled at a point in time, but it is reported as a maximum
    gauge value to the backend."""

    def __init__(self, meter_id: MeterId, writer: WriterUnion | None = None) -> None:
        super().__init__(meter_id, writer, "m")

    def set(self, value: float) -> None:
        self._writer.write(f"{self._line_prefix}{value}")
