"""Local Windows file handles used by the DDC3 reader and publisher."""
import ctypes
import msvcrt
import os
import stat
from contextlib import contextmanager
from pathlib import Path

import win32file as wf


def local(path):
    """Fail closed on device/UNC paths, alternate streams and reparse points."""
    path = Path(path)
    if path.drive and (len(path.drive) != 2 or not path.root):
        raise ValueError("unsafe")
    path = path.absolute()
    if (len(path.drive) != 2 or ":" in str(path)[2:] or
            any(p == ".." or p.endswith((" ", ".")) for p in path.parts)
            or wf.GetDriveType(path.anchor) not in (2, 3, 6)):
        raise ValueError("unsafe")
    for part in reversed([path, *path.parents]):
        reserved = getattr(os.path, "isreserved", None)
        if (reserved(part.name) if reserved else part.is_reserved()):
            raise ValueError("unsafe")
        try:
            if part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("unsafe")
        except FileNotFoundError:
            if part != path:
                raise
    return path


@contextmanager
def source(path, *, recovery=False):
    access = 0x80000000 | (0x10000 if recovery else 0)
    handle = wf.CreateFile(str(local(path)), access, 1, None, 3, 0x00200000, None)
    try:
        if (wf.GetFileType(handle) != 1 or
                wf.GetFileInformationByHandle(handle)[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("unsafe")
        fd = msvcrt.open_osfhandle(int(handle), os.O_RDONLY | os.O_BINARY)
        handle.Detach()
    except BaseException:
        handle.Close()
        raise
    with os.fdopen(fd,"rb") as f:
        yield f


_set_info = ctypes.WinDLL("kernel32", use_last_error=True).SetFileInformationByHandle
_set_info.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint)
_set_info.restype = ctypes.c_int


def set_info(f, kind, data):
    if not _set_info(msvcrt.get_osfhandle(f.fileno()), kind, ctypes.byref(data), ctypes.sizeof(data)):
        raise ctypes.WinError(ctypes.get_last_error())


def disposition(f, remove):
    set_info(f, wf.FileDispositionInfo, ctypes.c_ubyte(remove))


def rename_open(f, target):
    # FILE_RENAME_INFO with ReplaceIfExists=FALSE, no second lookup of source.
    absolute = str(local(target))
    name = absolute.encode("utf-16-le")

    class RenameInfo(ctypes.Structure):
        _fields_ = [("flags", ctypes.c_uint), ("root", ctypes.c_void_p),
                    ("length", ctypes.c_uint), ("name", ctypes.c_char * (len(name)+2))]

    info = RenameInfo()
    info.length = len(name)
    ctypes.memmove(ctypes.addressof(info) + RenameInfo.name.offset, name, len(name))
    set_info(f, wf.FileRenameInfo, info)
