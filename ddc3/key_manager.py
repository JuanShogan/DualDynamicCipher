import hmac
import os
from .windows_io import source

import win32crypt
from argon2.low_level import Type, hash_secret_raw
from .crypto import crypto_policy as policy
from .crypto.crypto_backend import CryptoBackend as backend
from .crypto.key_derivation import derive as derive

PASSWORD, WINDOWS, PORTABLE = 1, 2, 3


class Fault(ValueError):
    """Stable codes for localized diagnostics."""


def require(ok, code="damaged"):
    if not ok:
        raise Fault(code)


def tag(secret, uid, role, value):
    return backend.authenticate(derive(secret, uid, role), value)


def kek(password, salt):
    require(isinstance(password,str) and password, "needpass")
    require(len(salt)==16)
    return hash_secret_raw(password.encode(), salt, *policy.ARGON, Type.ID, version=policy.VERSION)


def wrap(prefix, secret, password):
    require(len(secret) == 32 and len(prefix) == 22)
    if prefix[5] == PASSWORD:
        require(isinstance(password,str) and 12 <= len(password) <= 32767 and not password.isspace(), "short")
        salt, nonce = os.urandom(16), os.urandom(12)
        return salt + nonce + backend.cipher(kek(password, salt)).encrypt(nonce, secret, prefix)
    if prefix[5] == WINDOWS:
        return win32crypt.CryptProtectData(secret, "DDC3", prefix, None, None, 1)
    require(prefix[5] == PORTABLE)
    return b""


def unwrap(prefix, body, password):
    require(len(prefix)==22 and 0 < len(body) <= policy.MAX_ENVELOPE)
    mode = prefix[5]
    require(mode in (PASSWORD, WINDOWS))
    if mode == PASSWORD:
        require(len(body) == policy.WRAPPED)
        cipher = backend.cipher(kek(password, body[:16]))
        return cipher.decrypt(body[16:28], body[28:], prefix)
    try:
        result = win32crypt.CryptUnprotectData(body, prefix, None, None, 1)[1]
    except Exception:
        raise Fault("account") from None
    require(len(result)==policy.KEY, "badkey")
    return result


_RAW = object()


def record(uid, secret, password=_RAW):
    # Omitting the argument requests a raw portable key. Never downgrade a
    # password-wrapping request when the supplied password is empty.
    require(len(uid) == 16 and len(secret) == 32)
    protected = password is not _RAW
    if protected:
        require(isinstance(password, str) and password, "needpass")
    prefix = b"DDK3\x01" + bytes([PASSWORD if protected else PORTABLE]) + uid
    value = prefix + (wrap(prefix, secret, password) if protected else secret)
    return value + tag(secret, uid, b"record", value)


def load(path, password=""):
    require(path, "needkey")
    with source(path) as f:
        raw = f.read(policy.MAX_RECORD+1)
    return verify_record(raw,password)


def verify_record(raw: bytes, password: str = "") -> tuple[bytes, bytes, int, bytes]:
    require(raw[:5] == b"DDK3\x01" and len(raw) in (86, 130), "badkey")
    uid, mode, body = raw[6:22], raw[5], raw[22:-32]
    require((mode, len(body)) in ((PASSWORD, 76), (PORTABLE, 32)), "badkey")
    secret = body if mode == PORTABLE else unwrap(raw[:22], body, password)
    require(len(secret) == 32 and hmac.compare_digest(
        tag(secret, uid, b"record", raw[:-32]), raw[-32:]), "badkey")
    return uid, secret, mode, raw
