import hmac
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from . import crypto_policy as policy


class CryptoBackend:
    @staticmethod
    def cipher(key: bytes) -> AESGCM:
        if len(key) != policy.KEY:
            raise ValueError("badkey")
        return AESGCM(key)

    @classmethod
    def encrypt_aead(
        cls, key: bytes, nonce: bytes, plaintext: bytes, aad: bytes
    ) -> bytes:
        if len(nonce) != policy.NONCE:
            raise ValueError("nonce")
        return cls.cipher(key).encrypt(nonce, plaintext, aad)

    @classmethod
    def decrypt_aead(
        cls, key: bytes, nonce: bytes, ciphertext: bytes, aad: bytes
    ) -> bytes:
        if len(nonce) != policy.NONCE:
            raise ValueError("nonce")
        return cls.cipher(key).decrypt(nonce, ciphertext, aad)

    @staticmethod
    def derive_key(
        secret: bytes, salt: bytes, info: bytes, length: int = policy.KEY
    ) -> bytes:
        return HKDF(policy.HASH(), length, salt, info).derive(secret)

    @staticmethod
    def authenticate(key: bytes, data: bytes) -> bytes:
        return hmac.digest(key, data, "sha256")

    @classmethod
    def verify_authentication(cls, key: bytes, data: bytes, tag: bytes) -> bool:
        return hmac.compare_digest(cls.authenticate(key, data), tag)
