"""Local Windows file handles used by the DDC3 reader and publisher."""
import ctypes
import msvcrt
import os
from typing import BinaryIO, Iterator
from contextlib import contextmanager

import win32file as wf


from .storage.file_validator import local as local, verify_handle


@contextmanager
def owned_stream(fd: int, mode: str) -> Iterator[BinaryIO]:
    # Keep ownership explicit even if buffered stream construction fails.
    try:
        with os.fdopen(fd, mode, closefd=False) as stream:
            yield stream
    finally:
        os.close(fd)


@contextmanager
def source(path, *, recovery=False):
    access = 0x80000000 | (0x10000 if recovery else 0)
    expected = local(path)
    handle = wf.CreateFile(str(expected), access, 1, None, 3, 0x00200000, None)
    try:
        verify_handle(handle, expected)
        fd = msvcrt.open_osfhandle(int(handle), os.O_RDONLY | os.O_BINARY)
        handle.Detach()
    except BaseException:
        handle.Close()
        raise
    with owned_stream(fd, "rb") as f:
        yield f


_set_info = ctypes.WinDLL("kernel32", use_last_error=True).SetFileInformationByHandle
_set_info.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint)
_set_info.restype = ctypes.c_int


def set_handle_info(handle: int, kind: int, data: object) -> None:
    if not _set_info(handle, kind, ctypes.byref(data), ctypes.sizeof(data)):
        raise ctypes.WinError(ctypes.get_last_error())


def set_info(f, kind, data):
    set_handle_info(msvcrt.get_osfhandle(f.fileno()), kind, data)


def arm_cleanup(handle: int) -> None:
    set_handle_info(handle, wf.FileDispositionInfo, ctypes.c_ubyte(1))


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
