from pathlib import Path
from hashlib import sha256
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLineEdit, QPushButton
from vault import Vault, derive

DATA = bytes(range(256)) * 256


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def demonstrate(app, window_type, resume):
    folder = Path.cwd() / "DDC-demo"
    if not resume:
        folder.mkdir()
    sample = folder / "sample.bin"
    if resume:
        require(sample.read_bytes() == DATA and (folder / "vault.ddc").is_file(), "Sample or vault missing")
    else:
        sample.write_bytes(DATA)
    v = Vault(folder)
    w = window_type(v)
    w.setWindowTitle("DualDynamicCipher  /  Isolated demo  ·  Test files only")
    w.entry.setEchoMode(QLineEdit.Password)
    w.entry.setReadOnly(True)
    for button in w.findChildren(QPushButton):
        button.setEnabled(False)
    w.show()

    def frame(name, message):
        w.status.setText(message)
        require(w.grab().save(str(folder / (name + ".png"))), "Could not save screenshot")
        with (folder / "events.txt").open("a", encoding="utf8") as log:
            print(name, v.epoch, len(v.lock()), sha256(v.payload[-1]).hexdigest(), message, file=log)

    def steps():
        if resume:
            require(v.names == [sample.name], "Unexpected file list")
            w.entry.setText(v.token())
            w.check()
            v.export(sample.name, folder / "restored.bin", w.entry.text())
            require((folder / "restored.bin").read_bytes() == DATA, "Recovery failed")
            frame("06-restart", "06   Restart successful  ·  DPAPI recovery verified all 65,536 bytes")
            yield 7000
            return
        v.add(sample)
        w.refresh()
        w.entry.setText("invalid")
        w.check()
        require(w.status.text().endswith("Invalid"), "Invalid token accepted")
        frame("01-invalid", "01   Sample encrypted  ·  Invalid token rejected")
        yield 2200
        w.entry.setText(v.token())
        w.check()
        require(w.status.text().endswith("Valid"), "Current token rejected")
        old = v.epoch, v.lock(), sha256(derive(v.key, b"data")).digest(), sha256(v.payload[-1]).digest()
        frame("02-valid", "02   Valid token  ·  Waiting for the next round to test expiration")
        while v.epoch == old[0]:
            require(w.timer.isActive(), "Automatic rotation stopped")
            yield 300
        require(old[1] != v.lock() and len(old[1]) != len(v.lock()), "Lock unchanged")
        require(old[2] != sha256(derive(v.key, b"data")).digest(), "Data key unchanged")
        require(old[3] != sha256(v.payload[-1]).digest(), "Ciphertext unchanged")
        require(v.path.read_bytes() == b"".join(v.payload), "Stored data mismatch")
        frame("03-rotate", f"03   Lock length {len(old[1])} to {len(v.lock())}  ·  AES key rotated and data re-encrypted")
        yield 3000
        w.check()
        require(w.status.text().endswith("Expired"), "Expiration check failed")
        try:
            v.export(sample.name, folder / "blocked.bin", w.entry.text())
        except ValueError as error:
            require(str(error) == "Token Expired", "Unexpected error")
        require(not (folder / "blocked.bin").exists(), "Expired token allowed export")
        frame("04-expired", "04   Token expired  ·  Export denied")
        yield 3000
        w.entry.setText(v.token())
        v.export(sample.name, folder / "after.bin", w.entry.text())
        require((folder / "after.bin").read_bytes() == DATA, "Decryption failed after rotation")
        frame("05-export", "05   New token accepted  ·  All bytes match. Restarting shortly.")
        yield 3000

    flow = steps()

    def run():
        try:
            QTimer.singleShot(next(flow), run)
        except StopIteration:
            app.exit(0)
        except Exception as error:
            w.status.setText(str(error))
            (folder / "failure.txt").write_text(str(error), encoding="utf8")
            QTimer.singleShot(4000, lambda: app.exit(1))

    QTimer.singleShot(500, run)
    try:
        return app.exec()
    finally:
        v.close()
