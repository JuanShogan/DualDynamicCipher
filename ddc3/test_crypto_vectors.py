from unittest import TestCase
from .crypto import crypto_vectors as v
from .crypto.crypto_backend import CryptoBackend as B
from cryptography.exceptions import InvalidTag


class Vectors(TestCase):
    def test_public(self) -> None:
        for check in (v.aes, v.hkdf, v.mac, v.argon):
            self.assertTrue(check(), check.__name__)

    def test_bad_inputs(self) -> None:
        key, iv, aad = bytes(32), bytes(12), b"header"
        value = B.encrypt_aead(key, iv, b"sample", aad)
        self.assertEqual(B.decrypt_aead(key, iv, value, aad), b"sample")
        for field, args in {
            "key": (bytes([1]) * 32, iv, value, aad),
            "nonce": (key, bytes([1]) * 12, value, aad),
            "tag": (key, iv, value[:-1] + bytes([value[-1] ^ 1]), aad),
            "aad": (key, iv, value, b"other"),
        }.items():
            with self.subTest(field=field), self.assertRaises(InvalidTag):
                B.decrypt_aead(*args)
