from unittest import TestCase
from .crypto.crypto_policy import ARGON, BLOCK
from .crypto.nonce_policy import nonce


class Policy(TestCase):
    def test_bounds(self) -> None:
        self.assertEqual(ARGON,(3,65536,4,32))
        self.assertEqual(BLOCK,1048576)
        for x in (-1,2**96,True):
            with self.assertRaises(ValueError):
                nonce(x)
