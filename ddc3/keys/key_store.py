from pathlib import Path
import hmac
from .. import key_manager as km, file_operations as files


class KeyStore:
    load_record = staticmethod(km.load)
    create_record = staticmethod(km.record)
    verify_record = staticmethod(km.verify_record)

    @staticmethod
    def inspect_record(path: Path, password: str = "") -> tuple[str, int]:
        uid, _, mode, _ = km.load(path, password)
        return uid.hex(), mode

    @staticmethod
    def export_backup(
        path: Path, folder: Path, password: str, *, new: str | None = None
    ) -> tuple[str, int, Path]:
        uid, secret, mode, raw = km.load(path, password)
        if new is not None:
            raw = km.record(uid, secret, new)
            mode = km.PASSWORD
        kid, restored, actual, _ = km.verify_record(
            raw, password if new is None else new
        )
        km.require(
            uid == kid and mode == actual and hmac.compare_digest(secret, restored),
            "badkey",
        )
        dest = folder / (
            uid.hex() + (".backup.ddk" if new is None else ".protected.ddk")
        )
        files.write(dest, raw)
        return uid.hex(), mode, dest
