"""Versioned streams. Every entry point here runs in a worker."""
import hmac
import os
from typing import BinaryIO
from .windows_io import source

from .crypto.crypto_backend import CryptoBackend
from .crypto.crypto_policy import BLOCK, MAX_SIZE, MAX_ENVELOPE, META, TAG, WRAPPED
from .crypto.nonce_policy import nonce as nonce
import pair
from . import key_manager as km
from .key_manager import require

def validate_header(prefix: bytes) -> tuple[int, bytes]:
    require(len(prefix) == 22 and prefix[:5] == b"DDC3\x01"
            and prefix[5] in (1, 2, 3), "format")
    return prefix[5], prefix[6:]


def validate_envelope(mode: int, length: bytes) -> int:
    require(len(length) == 2)
    n = int.from_bytes(length, "big")
    require((mode == km.PASSWORD and n == WRAPPED) or
            (mode == km.WINDOWS and 0 < n <= MAX_ENVELOPE) or
            (mode == km.PORTABLE and n == 0))
    return n


def validate_block_count(size: int) -> int:
    require(type(size) is int and 0 <= size <= MAX_SIZE)
    return pair.blocks(size)


def validate_ciphertext_length(total: int, envelope: int) -> None:
    count, tail = divmod(total - (24 + envelope + 32 + (META + TAG)), BLOCK + TAG)
    require(not tail and 1 <= count <= pair.blocks(MAX_SIZE))


def identify(path):
    with source(path) as f:
        p = f.read(22)
    if p[:4] == b"DDC2":
        return "DDC2", km.PORTABLE
    require(len(p) == 22 and p[:5] == b"DDC3\x01" and p[5] in (1, 2, 3), "format")
    return "DDC3", p[5]


def _write_all(out: BinaryIO, value: bytes) -> None:
    if out.write(value) != len(value):
        raise OSError("short write")


def encode(src, out, name, size, mode, password, uid, master, progress):
    from .metadata import pack
    count = validate_block_count(size)
    require(type(mode) is int and mode in (1, 2, 3), "format")
    prefix = b"DDC3\x01" + bytes([mode]) + uid
    env = km.wrap(prefix, master, password)
    require(len(env) <= MAX_ENVELOPE)
    validate_envelope(mode, len(env).to_bytes(2, "big"))
    header = prefix + len(env).to_bytes(2, "big") + env
    meta = CryptoBackend.cipher(km.derive(master, uid, b"meta")).encrypt(nonce(0), pack(name, size), header)
    _write_all(out, header + km.tag(master, uid, b"header", header) + meta)
    cipher = CryptoBackend.cipher(km.derive(master, uid, b"data"))
    for i in range(count):
        n = min(BLOCK, size - BLOCK*i)
        chunk = src.read(n)
        require(len(chunk) == n, "changed")
        iv = nonce(i)
        _write_all(out, cipher.encrypt(iv, chunk.ljust(BLOCK, b"\0"), header + meta + iv))
        progress((i+1)*99//count)
    require(not src.read(1), "changed")


Info = tuple[str, int, bytes, bytes, bytes]


def parse(src: BinaryIO, key, password: str) -> Info:
    return parse_protection(src, key, password)[0]


def parse_protection(
    src: BinaryIO, key, password: str, *, staged_record: bytes | None = None
) -> tuple[Info, int]:
    """Read credentials once. Rotation can check its unpublished companion in memory."""
    from .metadata import unpack
    prefix = src.read(22)
    mode, uid = validate_header(prefix)
    length = src.read(2)
    n = validate_envelope(mode, length)
    total = os.fstat(src.fileno()).st_size
    validate_ciphertext_length(total, n)
    env = src.read(n)
    require(len(env) == n)
    header = prefix + length + env
    protection = mode
    if mode == km.PORTABLE:
        kid, secret, protection, _ = (
            km.load(key, password) if staged_record is None
            else km.verify_record(staged_record, password)
        )
        require(kid == uid, "badkey")
    else:
        secret = km.unwrap(prefix, env, password)
    require(len(secret) == 32 and hmac.compare_digest(
        src.read(32), km.tag(secret, uid, b"header", header)))
    meta = src.read((META + TAG))
    name, size = unpack(CryptoBackend.cipher(km.derive(secret, uid, b"meta")).decrypt(nonce(0), meta, header))
    require(os.fstat(src.fileno()).st_size == src.tell() + validate_block_count(size)*(BLOCK+TAG))
    info = name, size, header+meta, km.derive(secret, uid, b"data"), km.derive(secret, uid, b"monitor")
    return info, protection


def decode(src, out, info, progress):
    for chunk in authenticated_chunks(src, info, progress):
        if out is not None:
            _write_all(out, chunk)


def authenticated_chunks(src, info, progress):
    _, size, aad, key, _ = info
    cipher = CryptoBackend.cipher(key)
    count = validate_block_count(size)
    for i in range(count):
        iv = nonce(i)
        chunk = cipher.decrypt(iv, src.read(BLOCK+TAG), aad + iv)
        n = min(BLOCK, size - BLOCK*i)
        require(len(chunk) == BLOCK and not any(chunk[n:]))
        yield chunk[:n]
        progress((i+1)*99//count)
    require(not src.read(1))
