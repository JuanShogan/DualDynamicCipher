from pathlib import PureWindowsPath
import struct
from .key_manager import require


def safe(name):
    require(name and name not in (".", "..") and name == name.rstrip(" .")
            and not any(c in "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069" for c in name)
            and not PureWindowsPath(name).is_reserved()
            and all(ord(c) >= 32 and c not in '<>:"/\\|?*' for c in name), "unsafe")
    return name


def pack(name, size):
    data = safe(name).encode()
    require(len(data) <= 1014, "unsafe")
    return (struct.pack(">QH", size, len(data)) + data).ljust(1024, b"\0")


def validate_metadata(data: bytes) -> tuple[str, int]:
    require(len(data) == 1024)
    size, n = struct.unpack(">QH", data[:10])
    require(n <= 1014 and not any(data[10+n:]))
    return safe(data[10:10+n].decode()), size


unpack = validate_metadata
