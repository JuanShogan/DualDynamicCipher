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
    progress: Callable[[int], None] = lambda n: None,
) -> tuple[Path, Path | None]:
    km.require(confirmed is True and mode in (1, 2, 3), "cancelled")
    with files.source(path) as src:
        old = fmt.parse(src, key, password)
        # Verify the retained original before starting a new transaction.
        fmt.decode(src, None, old, lambda n: progress(n // 2))
        src.seek(len(old[2]) + 32)
        uid, secret = os.urandom(16), pair.secret()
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
                lambda n: progress(50 + n // 2),
            )
        return dest, companion[0] if companion else None
