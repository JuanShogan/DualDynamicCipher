"""Versioned streams. Every entry point here runs in a worker."""
import hmac
import os
from .windows_io import source

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import pair
from . import key_manager as km
from .key_manager import require, Fault

BLOCK = pair.BLOCK


def nonce(i):
    return i.to_bytes(12, "big")


def identify(path):
    with source(path) as f:
        p = f.read(22)
    if p[:4] == b"DDC2":
        return "DDC2", km.PORTABLE
    require(len(p) == 22 and p[:5] == b"DDC3\x01" and p[5] in (1, 2, 3), "format")
    return "DDC3", p[5]


def encode(src, out, name, size, mode, password, uid, master, progress):
    from .metadata import pack
    prefix = b"DDC3\x01" + bytes([mode]) + uid
    env = km.wrap(prefix, master, password)
    require(len(env) <= 4096)
    header = prefix + len(env).to_bytes(2, "big") + env
    meta = AESGCM(km.derive(master, uid, b"meta")).encrypt(nonce(0), pack(name, size), header)
    out.write(header + km.tag(master, uid, b"header", header) + meta)
    cipher = AESGCM(km.derive(master, uid, b"data"))
    count = pair.blocks(size)
    for i in range(count):
        n = min(BLOCK, size - BLOCK*i)
        chunk = src.read(n)
        require(len(chunk) == n, "changed")
        iv = nonce(i)
        out.write(cipher.encrypt(iv, chunk.ljust(BLOCK, b"\0"), header + meta + iv))
        progress((i+1)*99//count)
    require(not src.read(1), "changed")


def parse(src, key, password):
    from .metadata import unpack
    prefix = src.read(22)
    require(len(prefix) == 22 and prefix[:5] == b"DDC3\x01", "format")
    uid, mode = prefix[6:], prefix[5]
    length = src.read(2)
    n = int.from_bytes(length, "big")
    require(len(length) == 2 and n <= 4096)
    require((mode == km.PASSWORD and n == 76) or
            (mode == km.WINDOWS and n > 0) or
            (mode == km.PORTABLE and n == 0))
    env = src.read(n)
    require(len(env) == n)
    header = prefix + length + env
    if mode == km.PORTABLE:
        require(not n)
        kid, secret, _, _ = km.load(key, password)
        require(kid == uid, "badkey")
    else:
        secret = km.unwrap(prefix, env, password)
    require(len(secret) == 32 and hmac.compare_digest(
        src.read(32), km.tag(secret, uid, b"header", header)))
    meta = src.read(1040)
    name, size = unpack(AESGCM(km.derive(secret, uid, b"meta")).decrypt(nonce(0), meta, header))
    require(os.fstat(src.fileno()).st_size == src.tell() + pair.blocks(size)*(BLOCK+16))
    return name, size, header+meta, km.derive(secret, uid, b"data"), km.derive(secret, uid, b"monitor")


def decode(src, out, info, progress):
    _, size, aad, key, _ = info
    cipher = AESGCM(key)
    count = pair.blocks(size)
    for i in range(count):
        iv = nonce(i)
        chunk = cipher.decrypt(iv, src.read(BLOCK+16), aad + iv)
        n = min(BLOCK, size - BLOCK*i)
        require(len(chunk) == BLOCK and not any(chunk[n:]))
        if out is not None:
            out.write(chunk[:n])
        progress((i+1)*99//count)
    require(not src.read(1))
