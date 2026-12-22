from unittest import TestCase
from .crypto import crypto_vectors as v
from .crypto.crypto_backend import CryptoBackend as B
from cryptography.exceptions import InvalidTag


class Vectors(TestCase):
    def test_public(self) -> None:
        for check in (v.aes,v.hkdf,v.mac,v.argon):
            self.assertTrue(check(),check.__name__)

    def test_bad_inputs(self) -> None:
        for key,iv,tag in ((bytes([1])*32,bytes(12),bytes(16)),(bytes(32),bytes([1])*12,bytes(16)),(bytes(32),bytes(12),bytes([1])*16)):
            with self.assertRaises(InvalidTag):
                B.decrypt_aead(key,iv,tag,b"")
