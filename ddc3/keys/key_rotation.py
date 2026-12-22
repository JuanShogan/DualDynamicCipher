"""Opt-in copy operation. Original ciphertext and credentials remain valid."""

from collections.abc import Callable, Iterator
from pathlib import Path
import os
import pair
from .. import key_manager as km, file_operations as files, ddc3_format as fmt


class _Blocks:
    """Adapt authenticated DDC3 blocks to encode's identical block schedule."""

    def __init__(self, chunks: Iterator[bytes]) -> None:
        self.chunks = chunks

    def read(self, n: int) -> bytes:
        chunk = next(self.chunks, b"")
        km.require(len(chunk) <= n)
        return chunk


def rotate(
    path: Path,
    folder: Path,
    *,
    mode: int,
    confirmed: bool,
    key: Path | None = None,
    password: str = "",
    new_password: str = "",
    allow_raw_export: bool = False,
    progress: Callable[[int], None] = lambda n: None,
) -> tuple[Path, Path | None]:
    """Create a new pair or envelope without revoking the retained input.

    Exporting a protected input to a raw portable record requires separate
    consent. new_password applies only to password-enveloped output.
    """
    km.require(confirmed is True, "cancelled")
    km.require(
        type(mode) is int and mode in (km.PASSWORD, km.WINDOWS, km.PORTABLE), "format"
    )
    # A password must never be silently discarded for a different protection mode.
    km.require(mode == km.PASSWORD or new_password == "", "mismatch")
    with files.source(path) as src:
        old, protection = fmt.parse_protection(src, key, password)
        if mode == km.PORTABLE and protection != km.PORTABLE:
            km.require(allow_raw_export is True, "cancelled")
        data_start = src.tell()
        # Verify the retained original before starting a new transaction.
        fmt.decode(src, None, old, lambda n: progress(n // 3))
        src.seek(data_start)
        uid, secret = os.urandom(16), pair.secret()
        km.require(uid != old[2][6:22], "badkey")
        dest = folder / (uid.hex() + ".ddc")
        companion = None
        if mode == km.PORTABLE:
            companion = (dest.with_suffix(".ddk"), km.record(uid, secret))
        with files.stage(dest, companion=companion) as out:
            blocks = _Blocks(fmt.authenticated_chunks(src, old, lambda n: None))
            fmt.encode(
                blocks,
                out,
                old[0],
                old[1],
                mode,
                new_password,
                uid,
                secret,
                lambda n: progress(33 + n // 3),
            )
            # Authenticate the credential, metadata and every
            # block on the same private output handle before either final rename.
            out.seek(0)
            fresh, actual = fmt.parse_protection(
                out,
                None,
                new_password,
                staged_record=companion[1] if companion else None,
            )
            km.require(
                actual == mode and fresh[2][6:22] == uid and fresh[:2] == old[:2]
            )
            km.require(fresh[3] != old[3], "badkey")
            src.seek(data_start)
            before = fmt.authenticated_chunks(src, old, lambda n: None)
            after = fmt.authenticated_chunks(
                out, fresh, lambda n: progress(66 + n // 3)
            )
            for original, restored in zip(before, after, strict=True):
                km.require(original == restored)
        return dest, companion[0] if companion else None
