"""NIST GCM AES-256 empty input, RFC 5869 A.1, RFC 4231 case 1, RFC 9106 section 5.3."""

from argon2.low_level import Type, core, ffi, lib
from .crypto_backend import CryptoBackend as B


def aes() -> bool:
    return (
        B.encrypt_aead(bytes(32), bytes(12), b"", b"").hex()
        == "530f8afbc74536b9a963b4f1c4cb738b"
    )


def hkdf() -> bool:
    return (
        B.derive_key(b"\x0b" * 22, bytes(range(13)), bytes(range(240, 250)), 42).hex()
        == "3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865"
    )


def mac() -> bool:
    return B.verify_authentication(
        b"\x0b" * 20,
        b"Hi There",
        bytes.fromhex(
            "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"
        ),
    )


def argon() -> bool:
    # The public vector has secret and associated data, unlike DDC3 envelopes.
    out, pwd, salt, secret, ad = [
        ffi.new("uint8_t[]", bytes([i]) * n) for i, n in enumerate((32, 32, 16, 8, 12))
    ]
    ctx = ffi.new(
        "argon2_context *",
        dict(
            out=out,
            outlen=32,
            pwd=pwd,
            pwdlen=32,
            salt=salt,
            saltlen=16,
            secret=secret,
            secretlen=8,
            ad=ad,
            adlen=12,
            t_cost=3,
            m_cost=32,
            lanes=4,
            threads=4,
            version=19,
        ),
    )
    return (
        core(ctx, Type.ID.value) == lib.ARGON2_OK
        and bytes(ffi.buffer(out, 32)).hex()
        == "0d640df58d78766c08c037a34a8b53c9d01ef0452d75b65eb52520e96b01e659"
    )
