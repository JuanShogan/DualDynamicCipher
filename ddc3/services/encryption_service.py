from pathlib import Path
from typing import Any, Callable
from .. import file_operations as files, key_manager as km
from ..ddc3_format import identify
from ..keys.key_store import KeyStore
from .security_service import SecurityAuditor


class EncryptionService:
    def __init__(self, step: Callable[[int], None]) -> None:
        self.step = step
        self.completed = 0

    def execute(self, a: str, v: dict[str, Any]) -> object:
        if a == "identify":
            return identify(v["path"])
        if a in ("check", "report"):
            return SecurityAuditor().run_all_checks(
                v["auth"], v["protection"], Path(v["dest"]) if a == "report" else None
            )
        if a == "import":
            uid, mode = KeyStore.inspect_record(Path(v["vk"]), v["vp"])
            return (uid, mode, "used"), ""
        if a in ("protect", "export"):
            km.require(v["vo"], "missing")
            if a == "protect":
                self.validate(v["new"], v["repeat"])
            uid, mode, path = KeyStore.export_backup(
                Path(v["vk"]),
                Path(v["vo"]),
                v["vp"],
                new=v["new"] if a == "protect" else None,
            )
            return (uid, mode, "copied"), str(path)
        km.require(a in ("encrypt", "decrypt", "recover"), "format")
        if a == "encrypt":
            paths, mode = v["files"], v["mode"]
            km.require(paths and v["1"] and (mode != 3 or v["keys"]), "missing")
            if mode == 1:
                self.validate(v["pw"], v["again"])
            for i, path in enumerate(paths):
                self.step(i * 100 // len(paths))
                data, key, seed = files.encrypt(
                    path,
                    v["1"],
                    mode,
                    v["pw"],
                    v["keys"],
                    lambda n, i=i: self.step((100 * i + n) // len(paths)),
                )
                self.completed += 1
            return f"{len(paths)}  ·  {data.name}", seed, mode, "DDC3"
        km.require(v["encrypted"], "missing")
        path = v["encrypted"][0]
        fmt, mode = identify(path)
        if a == "recover":
            target = files.recover(path, v["key"], v["open"], self.step)
            return str(target), None, mode, fmt
        km.require(v["2"], "missing")
        dest, seed = files.decrypt(
            path, v["2"], v["key"], v["open"], v["name"], self.step
        )
        return str(dest), seed, mode, fmt

    @staticmethod
    def validate(password: str, confirm: str) -> None:
        km.require(password == confirm, "mismatch")
        km.require(len(password) >= 12 and not password.isspace(), "short")
