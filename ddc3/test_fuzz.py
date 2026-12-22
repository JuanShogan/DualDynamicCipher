from unittest import TestCase
from hypothesis import given, settings, strategies as st
from . import ddc3_format as fmt, key_manager as km


class Fuzz(TestCase):
    @settings(max_examples=500,derandomize=True)
    @given(st.binary(min_size=1,max_size=512))
    def test_record_suffix(self, suffix: bytes) -> None:
        raw = km.record(bytes(16),bytes(32))
        with self.assertRaises(km.Fault):
            km.verify_record(raw+suffix)

    @settings(max_examples=500,derandomize=True)
    @given(st.integers(0,255),st.integers(0,65535))
    def test_envelope(self, mode: int, n: int) -> None:
        value=n.to_bytes(2,"big")
        if (mode,n) in ((1,76),(3,0)) or (mode==2 and 1<=n<=4096):
            self.assertEqual(fmt.validate_envelope(mode,value),n)
        else:
            with self.assertRaises(km.Fault):
                fmt.validate_envelope(mode,value)

    @settings(max_examples=500,derandomize=True)
    @given(st.integers(1,2**64-1))
    def test_lengths(self, n: int) -> None:
        with self.assertRaises(km.Fault):
            fmt.validate_ciphertext_length(1097+n*(1048576+16),0)
