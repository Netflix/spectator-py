import logging
from ctypes import c_uint64

from spectator.meter import Meter
from spectator.meter.meter_id import MeterId
from spectator.writer.new_writer import WriterUnion


class MonotonicCounterUint(Meter):
    """The value is a monotonically increasing number of an uint64 data type. These kinds of
    values are commonly seen in networking metrics, such as bytes-per-second. A minimum of two
    samples must be received in order for SpectatorD to calculate a delta value and report it to
    the backend."""

    def __init__(self, meter_id: MeterId, writer: WriterUnion | None = None) -> None:
        super().__init__(meter_id, writer, "U")
        self._logger = logging.getLogger(__name__)

    def set(self, amount: c_uint64 | int) -> None:
        if isinstance(amount, c_uint64):
            value = amount.value
        elif isinstance(amount, int) and not isinstance(amount, bool):
            # an int is wrapped to 64 bits, exactly like c_uint64(amount)
            value = c_uint64(amount).value
        else:
            self._logger.warning(
                "MonotonicCounterUint.set ignoring unsupported value type: %s",
                type(amount).__name__,
            )
            return
        line = f"{self._meter_type_symbol}:{self._id.spectatord_id}:{value}"
        self._writer.write(line)
