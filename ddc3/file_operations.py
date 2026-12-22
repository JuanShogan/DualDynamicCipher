import msvcrt
import os
import uuid
from threading import Event
from contextlib import contextmanager
from pathlib import Path

import win32api
import win32file as wf
import win32security as ws

import pair
from .storage.file_validator import verify_handle
from .storage.file_transaction import FileTransaction
from .storage.recovery_manager import State, RecoveryManager
from . import ddc3_format as fmt, key_manager as km
from .metadata import safe
from .windows_io import arm_cleanup, disposition, local, owned_stream, rename_open, source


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


@contextmanager
def stage(dest, *, companion=None, published: Event | None = None):
    """Keep exclusive ownership through publish. Never unlink by pathname."""
    dest = local(dest)
    safe(dest.name)
    if dest.exists():
        raise FileExistsError()
    tmp = dest.with_name(".ddc-" + uuid.uuid4().hex + ".part")
    handle = wf.CreateFile(str(tmp), 0xC0010000, 0, acl(), 1, 128, None)
    try:
        arm_cleanup(int(handle))
        verify_handle(handle, tmp)
        fd = msvcrt.open_osfhandle(int(handle), os.O_BINARY | os.O_RDWR)
        handle.Detach()
    except BaseException:
        handle.Close()
        raise
    with owned_stream(fd, "w+b") as f:
        raw = msvcrt.get_osfhandle(f.fileno())
        sd = ws.GetSecurityInfo(raw, ws.SE_FILE_OBJECT, ws.DACL_SECURITY_INFORMATION)
        dacl = sd.GetSecurityDescriptorDacl()
        km.require(dacl and dacl.GetAceCount() == 1 and dacl.GetAce(0)[2] == sid()
                   and sd.GetSecurityDescriptorControl()[0] & 0x1000, "acl")
        tx = FileTransaction(f)
        key_published = Event()
        try:
            yield f
            tx.verify()
            tx.move(State.COMMITTING)
            disposition(f, False)
            if companion is None:
                rename_open(f, dest)
                if published is not None:
                    published.set()
                tx.move(State.COMMITTED)
                return
            rename_open(f, dest.with_suffix(".ddc.pending"))
            write(*companion, published=key_published)
        except BaseException as exc:
            # A key may already be visible even when closing its handle failed.
            # In that case the pending ciphertext is the only recoverable copy.
            if key_published.is_set():
                tx.move(State.RECOVERY_REQUIRED)
                if isinstance(exc, Exception):
                    raise km.Fault("pending") from None
                raise
            tx.rollback()
            raise
        # A companion is now committed. Preserve the pending data on failure.
        try:
            rename_open(f, dest)
            tx.move(State.COMMITTED)
        except (OSError, ValueError):
            tx.move(State.RECOVERY_REQUIRED)
            raise km.Fault("pending") from None


def write(dest, raw: bytes, *, published: Event | None = None) -> None:
    with stage(dest, published=published) as out:
        if out.write(raw) != len(raw):
            raise OSError("short write")
        out.seek(0)
        km.require(out.read(len(raw)+1) == raw)


def encrypt(path, folder, mode, password="", keys=None, progress=lambda n: None):
    path, folder = Path(path), Path(folder)
    uid, secret = os.urandom(16), pair.secret()
    data = folder / (uid.hex() + ".ddc")
    portable = mode == km.PORTABLE
    key = Path(keys or folder) / (uid.hex() + ".ddk") if portable else None
    companion = (key, km.record(uid, secret)) if portable else None
    with source(path) as src:
        before = os.fstat(src.fileno())
        with stage(data, companion=companion) as out:
            fmt.encode(src, out, path.name, before.st_size, mode, password, uid, secret, progress)
            after = os.fstat(src.fileno())
            km.require((before.st_mtime_ns, before.st_size) ==
                       (after.st_mtime_ns, after.st_size), "changed")
    return data, key, km.derive(secret, uid, b"monitor")


def decrypt(path, folder, key=None, password="", name="", progress=lambda n: None):
    return decrypt_details(path, folder, key, password, name, progress)[:2]


def decrypt_details(path, folder, key, password, name, progress) -> tuple[Path, bytes, int, str]:
    """Report the format and mode from the handle that supplied authenticated bytes."""
    path = Path(path)
    with source(path) as src:
        magic = src.read(4)
        src.seek(0)
        if magic == b"DDC2":
            km.require(key, "needkey")
            try:
                with source(key) as stream:
                    h, size, k, seed = pair.read_pair(src, stream)
            except ValueError:
                raise km.Fault("badkey") from None
            mode, version = km.PORTABLE, "DDC2"
            dest = Path(folder) / safe(name or ("restored-" + path.stem))
            with stage(dest) as out:
                pair.transform(src, out, h, size, k, True, progress)
        else:
            info = fmt.parse(src, key, password)
            dest = Path(folder) / safe(name or info[0])
            seed = info[-1]
            mode, version = info[2][5], "DDC3"
            with stage(dest) as out:
                fmt.decode(src, out, info, progress)
    return dest, seed, mode, version


def recover(path, key, password="", progress=lambda n: None):
    path = Path(path)
    km.require(path.name.endswith(".ddc.pending"), "format")
    with source(path, recovery=True) as src:
        recovery = RecoveryManager()
        recovery.move(State.VERIFYING)
        info = fmt.parse(src, key, password)
        km.require(info[2][5] == km.PORTABLE)
        fmt.decode(src, None, info, progress)
        recovery.move(State.COMMITTING)
        try:
            rename_open(src, path.with_suffix(""))
        except OSError:
            recovery.move(State.RECOVERY_REQUIRED)
            raise
        recovery.move(State.COMMITTED)
    return path.with_suffix("")
