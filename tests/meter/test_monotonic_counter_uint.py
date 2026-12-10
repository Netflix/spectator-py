import ctypes
import unittest

from spectator import MemoryWriter, MeterId, MonotonicCounterUint, NoopWriter


class MonotonicCounterUintTest(unittest.TestCase):
    tid = MeterId("monotonic_counter_uint")

    def test_noop_writer(self):
        c = MonotonicCounterUint(self.tid)
        self.assertTrue(isinstance(c.writer(), NoopWriter))

    def test_set(self):
        c = MonotonicCounterUint(self.tid, writer=MemoryWriter())
        self.assertTrue(c.writer().is_empty())

        c.set(ctypes.c_uint64(1))
        self.assertEqual("U:monotonic_counter_uint:1", c.writer().last_line())

    def test_set_int(self):
        c = MonotonicCounterUint(self.tid, writer=MemoryWriter())
        c.set(5)
        self.assertEqual("U:monotonic_counter_uint:5", c.writer().last_line())
        c.set(-1)
        self.assertEqual(
            "U:monotonic_counter_uint:18446744073709551615", c.writer().last_line()
        )

    def test_set_unsupported_type_does_not_raise(self):
        c = MonotonicCounterUint(self.tid, writer=MemoryWriter())
        for bad in ("1", 1.5, None, True):
            c.set(bad)  # type: ignore[arg-type]
        self.assertTrue(c.writer().is_empty())

    def test_set_negative(self):
        c = MonotonicCounterUint(self.tid, writer=MemoryWriter())
        self.assertTrue(c.writer().is_empty())

        c.set(ctypes.c_uint64(-1))
        self.assertEqual(
            "U:monotonic_counter_uint:18446744073709551615", c.writer().last_line()
        )
