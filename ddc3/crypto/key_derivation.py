from .crypto_backend import CryptoBackend
from .crypto_policy import KEY, UID

ROLES = (b"meta", b"data", b"header", b"record", b"monitor")


def derive(secret: bytes, uid: bytes, role: bytes) -> bytes:
    if len(secret) != KEY or len(uid) != UID or role not in ROLES:
        raise ValueError("badkey")
    return CryptoBackend.derive_key(secret, uid, b"DDC3/" + role)
