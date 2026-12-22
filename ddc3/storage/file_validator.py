import os
import stat
from pathlib import Path
import win32file as wf
import win32api


def verify_handle(handle: object, expected: Path) -> None:
    actual = wf.GetFinalPathNameByHandle(handle, 0)
    if (
        wf.GetFileType(handle) != 1
        or wf.GetFileInformationByHandle(handle)[0]
        & (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_DIRECTORY)
        or Path(actual.removeprefix("\\\\?\\")) != expected
    ):
        raise ValueError("unsafe")


def local(path: str | Path) -> Path:
    """Fail closed on device/UNC paths, alternate streams and reparse points."""
    path = Path(path)
    if path.drive and (len(path.drive) != 2 or not path.root):
        raise ValueError("unsafe")
    path = path.absolute()
    if (
        len(path.drive) != 2
        or ":" in str(path)[2:]
        or any(p == ".." or p.endswith((" ", ".")) for p in path.parts)
        or wf.GetDriveType(path.anchor) not in (2, 3, 6)
    ):
        raise ValueError("unsafe")
    for part in reversed([path, *path.parents]):
        reserved = getattr(os.path, "isreserved", None)
        if reserved(part.name) if reserved else part.is_reserved():
            raise ValueError("unsafe")
        try:
            if part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("unsafe")
        except FileNotFoundError:
            if part != path:
                raise
            # Expand DOS aliases before opening, never resolve links after opening.
            return Path(win32api.GetLongPathName(str(path.parent))) / path.name
    return Path(win32api.GetLongPathName(str(path)))
