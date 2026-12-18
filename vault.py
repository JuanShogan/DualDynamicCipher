import base64
import hmac
import json
import msvcrt
import os
import time
from pathlib import Path

import win32crypt
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

PUBLIC = "DDC-OPEN-1"
PERIOD = 60
LIMIT = 16 * 1024**2
MAGIC = b"DDC1"
random = os.urandom


def derive(key, purpose, salt=None):
    return HKDF(hashes.SHA256(), 32, salt, b"DDC1/" + purpose).derive(key)


def atomic(path, data, replace=True):
    tmp = path.with_name(path.name + ".pending")
    if not replace:
        if path.name.lower().rstrip(" .") == "vault.ddc.pending":
            raise ValueError("Reserved filename")
        tmp = path.with_name(".ddc-" + random(16).hex() + ".tmp")
    with tmp.open("xb") as f:
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        # On Windows rename refuses an existing destination.
        (os.replace if replace else os.rename)(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


class Vault:
    def __init__(self, folder, clock=time.time):
        self.clock = clock
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "vault.ddc"
        self.guard = (folder / "session.lock").open("a+b")
        try:
            msvcrt.locking(self.guard.fileno(), msvcrt.LK_NBLCK, 1)
            pending = folder / "vault.ddc.pending"
            if self.path.exists():
                self.read()
                pending.unlink(missing_ok=True)
            elif pending.exists():
                raise ValueError("Uncommitted initial vault found. Preserve the directory for inspection.")
            else:
                self.commit(self.slot(), random(32), random(32), {})
            self.tick()
        except BaseException:
            self.close()
            raise

    def close(self):
        self.guard.close()
        self.key = self.sign = self.payload = None

    def slot(self):
        return int(self.clock()) // PERIOD

    def read(self):
        raw = self.path.read_bytes()
        if raw[:4] != MAGIC:
            raise ValueError("Invalid format")
        end = 8 + int.from_bytes(raw[4:8], "big")
        state = win32crypt.CryptUnprotectData(raw[8:end], None, None, None, 1)[1]
        if len(state) != 72:
            raise ValueError("Invalid state")
        self.epoch = int.from_bytes(state[:8], "big")
        self.key, self.sign = state[8:40], state[40:]
        self.payload = raw[:end], raw[end:end+12], raw[end+12:]
        self.names = list(self.unpack())

    def unpack(self):
        aad, nonce, body = self.payload
        plain = AESGCM(derive(self.key, b"data")).decrypt(nonce, body, aad)
        return json.loads(plain)

    def commit(self, epoch, key, sign, files):
        state = epoch.to_bytes(8, "big") + key + sign
        blob = win32crypt.CryptProtectData(state, "DDC1", None, None, None, 1)
        aad = MAGIC + len(blob).to_bytes(4, "big") + blob
        nonce = random(12)
        plain = json.dumps(files, ensure_ascii=False).encode()
        body = AESGCM(derive(key, b"data")).encrypt(nonce, plain, aad)
        atomic(self.path, aad + nonce + body)
        self.epoch, self.key, self.sign = epoch, key, sign
        self.payload = aad, nonce, body
        self.names = list(files)

    def advance(self, files, epoch):
        salt = random(32)
        key = derive(self.key, b"next/" + epoch.to_bytes(8, "big"), salt)
        self.commit(epoch, key, self.sign, files)

    def tick(self):
        now = self.slot()
        if now < self.epoch:
            raise ValueError("Clock moved backwards. Rotation paused.")
        if now > self.epoch:
            self.advance(self.unpack(), now)

    def lock(self):
        msg = f"{PUBLIC}/{self.epoch}".encode()
        digest = hmac.digest(derive(self.key, b"lock"), msg, "sha256")
        return base64.b32encode(digest).decode()[:12 + self.epoch % 13]

    def tag(self, content):
        return hmac.digest(self.sign, content.encode(), "sha256")[:16].hex()

    def token(self):
        self.tick()
        content = f"{self.epoch}.{self.lock()}"
        return content + "." + self.tag(content)

    def verify(self, token):
        current = self.token()
        if hmac.compare_digest(current.encode(), token.encode()):
            return "Valid"
        parts = token.split(".")
        if len(parts) == 3 and parts[0].isascii() and parts[0].isdigit() and len(parts[0]) <= 20:
            if hmac.compare_digest(self.tag(".".join(parts[:2])).encode(), parts[2].encode()):
                if int(parts[0]) < self.epoch:
                    return "Expired"
        return "Invalid"

    def add(self, path):
        self.tick()
        path = Path(path)
        files = self.unpack()
        if path.name in files or len(files) >= 128:
            raise ValueError("Duplicate filename or 128-file limit reached")
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
        if len(data) + sum(len(base64.b64decode(x)) for x in files.values()) > LIMIT:
            raise ValueError("Total capacity is 16 MiB")
        files[path.name] = base64.b64encode(data).decode()
        self.commit(self.epoch, self.key, self.sign, files)

    def export(self, name, target, token):
        result = self.verify(token)
        if result != "Valid":
            raise ValueError("Token " + result)
        atomic(Path(target), base64.b64decode(self.unpack()[name]), False)
