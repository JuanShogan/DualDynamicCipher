from unittest import TestCase
from .crypto.key_derivation import derive


class Keys(TestCase):
    def test_isolation(self) -> None:
        self.assertNotEqual(derive(bytes(32),bytes(16),b"data"),derive(bytes(32),bytes(range(16)),b"data"))
        with self.assertRaises(ValueError):
            derive(bytes(32),bytes(16),b"unknown")
