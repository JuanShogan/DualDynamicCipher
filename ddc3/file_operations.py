import ctypes
import msvcrt
import os
import uuid
from contextlib import contextmanager
from pathlib import Path

import win32api
import win32file as wf
import win32security as ws

import pair
from . import ddc3_format as fmt, key_manager as km
from .metadata import safe


def sid():
    token = ws.OpenProcessToken(win32api.GetCurrentProcess(), 8)
    try:
        return ws.GetTokenInformation(token, ws.TokenUser)[0]
    finally:
        token.Close()


def acl():
    attrs = ws.SECURITY_ATTRIBUTES()
    sddl = "D:P(A;;FA;;;" + ws.ConvertSidToStringSid(sid()) + ")"
    attrs.SECURITY_DESCRIPTOR = ws.ConvertStringSecurityDescriptorToSecurityDescriptor(sddl, 1)
    return attrs


def restricted(path):
    desc = ws.GetFileSecurity(str(path), ws.DACL_SECURITY_INFORMATION)
    dacl = desc.GetSecurityDescriptorDacl()
    return bool(dacl and dacl.GetAceCount() == 1 and dacl.GetAce(0)[2] == sid()
                and desc.GetSecurityDescriptorControl()[0] & 0x1000)


def disposition(handle, remove):
    flag = ctypes.c_ubyte(remove)
    if not ctypes.windll.kernel32.SetFileInformationByHandle(
            ctypes.c_void_p(handle), 4, ctypes.byref(flag), 1):
        raise ctypes.WinError()


@contextmanager
def stage(dest):
    """Create user-only, delete-pending staging files on a local ACL-capable volume."""
    dest = Path(dest)
    safe(dest.name)
    if dest.exists():
        raise FileExistsError()
    tmp = dest.with_name(".ddc-" + uuid.uuid4().hex + ".part")
    handle = wf.CreateFile(str(tmp), 0xC0010000, 0, acl(), 1, 128, None)
    try:
        with os.fdopen(msvcrt.open_osfhandle(handle.Detach(), os.O_BINARY | os.O_RDWR), "w+b") as f:
            raw = msvcrt.get_osfhandle(f.fileno())
            disposition(raw, True)
            sd = ws.GetSecurityInfo(raw, ws.SE_FILE_OBJECT, ws.DACL_SECURITY_INFORMATION)
            dacl = sd.GetSecurityDescriptorDacl()
            km.require(dacl and dacl.GetAceCount() == 1 and dacl.GetAce(0)[2] == sid()
                       and sd.GetSecurityDescriptorControl()[0] & 0x1000, "acl")
            yield f
            f.flush()
            os.fsync(f.fileno())
            disposition(raw, False)
        os.rename(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def source(path):
    handle = wf.CreateFile(str(path), 0x80000000, 1, None, 3, 128, None)
    with os.fdopen(msvcrt.open_osfhandle(handle.Detach(), os.O_RDONLY | os.O_BINARY), "rb") as f:
        yield f


def write(dest, raw):
    with stage(dest) as out:
        out.write(raw)


def encrypt(path, folder, mode, password="", keys=None, progress=lambda n: None):
    path, folder = Path(path), Path(folder)
    uid, secret = os.urandom(16), pair.secret()
    data = folder / (uid.hex() + ".ddc")
    portable = mode == km.PORTABLE
    target = data.with_suffix(".ddc.pending") if portable else data
    with source(path) as src:
        before = os.fstat(src.fileno())
        with stage(target) as out:
            fmt.encode(src, out, path.name, before.st_size, mode, password, uid, secret, progress)
            after = os.fstat(src.fileno())
            km.require((before.st_mtime_ns, before.st_size) ==
                       (after.st_mtime_ns, after.st_size), "changed")
        key = None
        if portable:
            key = Path(keys or folder) / (uid.hex() + ".ddk")
            try:
                write(key, km.record(uid, secret))
            except BaseException:
                target.unlink(missing_ok=True)
                raise
            try:
                os.rename(target, data)
            except OSError:
                raise km.Fault("pending") from None
    return data, key, km.derive(secret, uid, b"monitor")


def decrypt(path, folder, key=None, password="", name="", progress=lambda n: None):
    path = Path(path)
    with source(path) as src:
        magic = src.read(4)
        src.seek(0)
        if magic == b"DDC2":
            km.require(key, "needkey")
            try:
                h, size, k, seed = pair.read_pair(src, key)
            except ValueError:
                raise km.Fault("badkey") from None
            dest = Path(folder) / safe(name or ("restored-" + path.stem))
            with stage(dest) as out:
                pair.transform(src, out, h, size, k, True, progress)
        else:
            info = fmt.parse(src, key, password)
            dest = Path(folder) / safe(name or info[0])
            seed = info[-1]
            with stage(dest) as out:
                fmt.decode(src, out, info, progress)
    return dest, seed


def recover(path, key, password="", progress=lambda n: None):
    path = Path(path)
    km.require(path.name.endswith(".ddc.pending"), "format")
    with source(path) as src:
        info = fmt.parse(src, key, password)
        km.require(info[2][5] == km.PORTABLE)
        fmt.decode(src, None, info, progress)
    os.rename(path, path.with_suffix(""))
    return path.with_suffix("")

