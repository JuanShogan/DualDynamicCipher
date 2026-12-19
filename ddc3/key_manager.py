import hmac
import os
from pathlib import Path

import win32crypt
from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

PASSWORD, WINDOWS, PORTABLE = 1, 2, 3


class Fault(ValueError):
    """Stable codes for localized diagnostics."""


def require(ok, code="damaged"):
    if not ok:
        raise Fault(code)


def derive(secret, uid, role):
    return HKDF(hashes.SHA256(), 32, uid, b"DDC3/" + role).derive(secret)


def tag(secret, uid, role, value):
    return hmac.digest(derive(secret, uid, role), value, "sha256")


def kek(password, salt):
    require(password, "needpass")
    return hash_secret_raw(password.encode(), salt, 3, 65536, 4, 32, Type.ID, version=19)


def wrap(prefix, secret, password):
    if prefix[5] == PASSWORD:
        salt, nonce = os.urandom(16), os.urandom(12)
        return salt + nonce + AESGCM(kek(password, salt)).encrypt(nonce, secret, prefix)
    if prefix[5] == WINDOWS:
        return win32crypt.CryptProtectData(secret, "DDC3", prefix, None, None, 1)
    require(prefix[5] == PORTABLE)
    return b""


def unwrap(prefix, body, password):
    mode = prefix[5]
    require(mode in (PASSWORD, WINDOWS))
    if mode == PASSWORD:
        require(len(body) == 76)
        cipher = AESGCM(kek(password, body[:16]))
        return cipher.decrypt(body[16:28], body[28:], prefix)
    try:
        return win32crypt.CryptUnprotectData(body, prefix, None, None, 1)[1]
    except Exception:
        raise Fault("account") from None


def record(uid, secret, password=""):
    prefix = b"DDK3\x01" + bytes([PASSWORD if password else PORTABLE]) + uid
    value = prefix + (wrap(prefix, secret, password) if password else secret)
    return value + tag(secret, uid, b"record", value)


def load(path, password=""):
    require(path, "needkey")
    with Path(path).open("rb") as f:
        raw = f.read(131)
    require(raw[:5] == b"DDK3\x01" and len(raw) in (86, 130), "badkey")
    uid, mode, body = raw[6:22], raw[5], raw[22:-32]
    require(mode in (PASSWORD, PORTABLE), "badkey")
    secret = body if mode == PORTABLE else unwrap(raw[:22], body, password)
    require(len(secret) == 32 and hmac.compare_digest(
        tag(secret, uid, b"record", raw[:-32]), raw[-32:]), "badkey")
    return uid, secret, mode, raw
