"""Portable DDC2 format. Windows-only atomic no-clobber publication."""
import hashlib
import hmac
import os
import struct
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

BLOCK = 1024 * 1024
HEAD = struct.Struct(">4s16sQ")
PERIOD_NS = 10_000_000


def secret(extra_entropy=None):
    # Optional QRNG provider must supply exactly 32 independent bytes.
    raw = os.urandom(32)
    if extra_entropy is None:
        return raw
    extra = extra_entropy(32)
    if not isinstance(extra, bytes) or len(extra) != 32:
        raise ValueError("Additional entropy source returned invalid data")
    return hashlib.sha256(raw + extra).digest()


def derive(master, uid, role):
    return HKDF(hashes.SHA256(), 32, uid, b"DDC2/" + role).derive(master)


def dynamic(seed, ns=None):
    slot = (time.time_ns() if ns is None else ns) // PERIOD_NS
    key = hmac.digest(seed, b"verify/" + struct.pack(">q", slot), "sha256")
    length = 32 + slot % 97
    lock = b"".join(hmac.digest(key, b"lock/" + bytes([i]), "sha256")
                    for i in range(2)).hex()[:length]
    return slot, lock, key


def blocks(size):
    return max(1, (size + BLOCK - 1) // BLOCK)


def read_pair(stream, keyfile):
    header = stream.read(HEAD.size)
    tag = stream.read(32)
    if hasattr(keyfile, "read"):
        key = keyfile.read(53)
    else:
        with Path(keyfile).open("rb") as f:
            key = f.read(53)
    if len(header) != HEAD.size or len(key) != 52 or key[:4] != b"DDK2":
        raise ValueError("Invalid format. Choose a DDC2 and DDK2 pair.")
    magic, uid, size = HEAD.unpack(header)
    master = key[20:]
    expected = hmac.digest(derive(master, uid, b"header"), header, "sha256")
    if magic != b"DDC2" or uid != key[4:20] or not hmac.compare_digest(tag, expected):
        raise ValueError("Wrong key or damaged header")
    if os.fstat(stream.fileno()).st_size != HEAD.size + 32 + size + blocks(size) * 16:
        raise ValueError("Invalid ciphertext length")
    return header, size, derive(master, uid, b"data"), derive(master, uid, b"monitor")


def inspect_pair(data, key):
    with Path(data).open("rb") as stream:
        return read_pair(stream, key)[3]


@contextmanager
def staged(target):
    target = Path(target)
    if os.name != "nt":
        raise OSError("This version requires Windows")
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite {target}")
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".ddc-", suffix=".part",
                                     delete=False) as f:
        tmp = Path(f.name)
        try:
            yield f
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.rename(tmp, target)  # Windows fails if target already exists
        finally:
            f.close()
            tmp.unlink(missing_ok=True)


def transform(src, out, header, size, key, decrypting, progress):
    cipher = AESGCM(key)
    count = blocks(size)
    last = -1
    for i in range(count):
        n = min(BLOCK, size - i * BLOCK) + (16 if decrypting else 0)
        chunk = src.read(n)
        if len(chunk) != n:
            raise ValueError("Incomplete read. The source may have changed.")
        nonce = i.to_bytes(12, "big")
        try:
            fn = cipher.decrypt if decrypting else cipher.encrypt
            result = fn(nonce, chunk, header + nonce)
            if out.write(result) != len(result):
                raise OSError("short write")
        except InvalidTag:
            raise ValueError("Authentication failed. The ciphertext may have been modified.") from None
        percent = (i + 1) * 99 // count
        if percent != last:
            progress(percent)
            last = percent
    if src.read(1):
        raise ValueError("File size changed")


def encrypt(source, data, keyfile, progress=lambda p: None, extra_entropy=None):
    if Path(data).suffix.lower() != ".ddc" or Path(keyfile).suffix.lower() != ".ddk":
        raise ValueError("Use .ddc and .ddk output extensions")
    if Path(keyfile).exists():
        raise FileExistsError(f"Refusing to overwrite key {keyfile}")
    uid, master = os.urandom(16), secret(extra_entropy)
    with Path(source).open("rb") as src:
        before = os.fstat(src.fileno())
        header = HEAD.pack(b"DDC2", uid, before.st_size)
        with staged(data) as out:
            out.write(header + hmac.digest(derive(master, uid, b"header"), header, "sha256"))
            transform(src, out, header, before.st_size, derive(master, uid, b"data"), False, progress)
            if before.st_mtime_ns != os.fstat(src.fileno()).st_mtime_ns:
                raise ValueError("Source modified. Please retry.")
            with staged(keyfile) as k:
                k.write(b"DDK2" + uid + master)
    progress(100)


def decrypt(data, keyfile, target, progress=lambda p: None):
    with Path(data).open("rb") as src:
        header, size, key, _ = read_pair(src, keyfile)
        with staged(target) as out:
            transform(src, out, header, size, key, True, progress)
    progress(100)
