"""Frozen DDC3 v1 constants. Future formats must supply a separate policy."""

from typing import Final
from cryptography.hazmat.primitives import hashes

KEY: Final = 32
TAG: Final = 16
NONCE: Final = 12
UID: Final = 16
BLOCK: Final = 1 << 20
MAX_SIZE: Final = (1 << 64) - 1
META: Final = 1024
MAX_RECORD: Final = 130
MAX_ENVELOPE: Final = 4096
WRAPPED: Final = 76
ARGON: Final = (3, 65536, 4, KEY)
VERSION: Final = 19
HASH: Final = hashes.SHA256
