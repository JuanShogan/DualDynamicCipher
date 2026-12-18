import os
import sys
import tempfile
import time
from pathlib import Path
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QListWidget, QLineEdit, QMessageBox, QFileDialog
)
from vault import Vault, PUBLIC, PERIOD

STYLE = """
QWidget {background:#101923;color:#edf5fa;font: 15px 'Segoe UI'}
QLabel#title {font-size:26px;font-weight:700}
QLabel#muted {color:#9cb4c8}
QLabel#code {font: bold 28px Consolas;color:#58e3c0}
QListWidget,QLineEdit {background:#192736;border:1px solid #304557;border-radius:8px;padding:10px}
QListWidget::item {padding:6px}
QPushButton {background:#263d50;padding:10px 16px;border-radius:7px}
QPushButton:hover {background:#385971}
QPushButton#primary {background:#55dbc0;color:#092825;font-weight:bold}
QProgressBar {background:#293c4c;border:none;border-radius:3px;height:6px;max-height:6px}
QProgressBar::chunk {background:#55dbc0;border-radius:3px}
"""


class Window(QWidget):
    def __init__(self, vault):
        super().__init__()
        self.v = vault
        self.setWindowTitle("DualDynamicCipher  /  Legacy vault")
        self.resize(780, 590)
        self.setStyleSheet(STYLE)
        box = QVBoxLayout(self)
        box.setContentsMargins(32, 26, 32, 26)
        box.setSpacing(13)

        def label(value, style="muted"):
            item = QLabel(value)
            item.setTextFormat(Qt.PlainText)
            item.setObjectName(style)
            box.addWidget(item)
            return item

        def row():
            line = QHBoxLayout()
            box.addLayout(line)
            return line

        def button(line, title, action, primary=False):
            item = QPushButton(title)
            if primary:
                item.setObjectName("primary")
            item.clicked.connect(lambda: self.run(action))
            line.addWidget(item)

        label("Legacy vault", "title")
        label(f"DualDynamicCipher    /    Current Windows user    /    Public input  {PUBLIC}")
        self.info = label("")
        self.code = label("", "code")
        self.bar = QProgressBar()
        self.bar.setRange(0, PERIOD)
        self.bar.setTextVisible(False)
        box.addWidget(self.bar)
        line = row()
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Enter a token or use the current session")
        self.entry.setFont(self.font())
        line.addWidget(self.entry)
        button(line, "Use current token", lambda: self.entry.setText(self.v.token()))
        button(line, "Verify", self.check)
        self.count = label("")
        self.files = QListWidget()
        box.addWidget(self.files)
        actions = row()
        button(actions, "Encrypt and import", self.add, True)
        button(actions, "Export selected file", self.export)
        actions.addStretch()
        actions.addWidget(QLabel("AES-256-GCM   ·   DPAPI"))
        self.status = label("Ready  ·  Import keeps the original. Export requires a current token.")
        self.status.setWordWrap(True)
        self.seen = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(500)
        self.refresh()

    def refresh(self):
        try:
            self.v.tick()
        except Exception as error:
            self.timer.stop()
            self.setEnabled(False)
            QMessageBox.critical(self, "Rotation paused", f"{error}\nCheck the clock and disk, then restart.")
            return
        remaining = PERIOD - int(self.v.clock()) % PERIOD
        lock = self.v.lock()
        self.info.setText(f"Lock   /   {len(lock)} characters        Round {self.v.epoch}        Re-encrypting in {remaining}s")
        self.bar.setValue(remaining)
        self.code.setText(lock)
        if self.seen != self.v.epoch:
            if self.seen is not None:
                self.status.setText("Key rotated and data re-encrypted. The current token has changed.")
            self.seen = self.v.epoch
        if self.files.count() != len(self.v.names):
            self.files.clear()
            self.files.addItems(self.v.names)
            self.files.setCurrentRow(0)
        self.count.setText(f"Encrypted files   /   {len(self.v.names)} items       Total limit 16 MiB")

    def run(self, action):
        try:
            action()
        except Exception as error:
            self.status.setText(f"Operation failed  ·  {error}")
        self.refresh()

    def check(self):
        result = self.v.verify(self.entry.text().strip())
        self.refresh()
        self.status.setText("Token  ·  " + result)

    def add(self):
        path = QFileDialog.getOpenFileName(self, "Choose a file to encrypt")[0]
        if path and QMessageBox.question(self, "Confirm encryption", f"Encrypt a copy and keep the original?\n{path}") == QMessageBox.Yes:
            self.v.add(path)
            self.status.setText("Encrypted copy imported. Original retained.")

    def export(self):
        if not self.files.currentItem():
            raise ValueError("Select a file first")
        name = self.files.currentItem().text()
        target = QFileDialog.getSaveFileName(self, "Save plaintext to a new file", name)[0]
        if target:
            self.v.export(name, target, self.entry.text().strip())
            self.status.setText("Plaintext exported  ·  " + target)


def main():
    app = QApplication(sys.argv)
    if "--demo" in sys.argv or "--resume-demo" in sys.argv:
        from demo import demonstrate
        return demonstrate(app, Window, "--resume-demo" in sys.argv)
    smoke = "--self-test" in sys.argv
    if smoke:
        tmp = tempfile.TemporaryDirectory()
        folder = Path(tmp.name)
    else:
        folder = Path(os.environ["LOCALAPPDATA"]) / "DualDynamicCipher"
    try:
        vault = Vault(folder)
    except Exception as error:
        if smoke:
            raise
        QMessageBox.critical(None, "Cannot open vault", f"Check for another instance, the Windows account, system clock and vault integrity.\n{folder}\n{error}")
        return 1
    try:
        window = Window(vault)
        if smoke:
            test = folder / "demo.txt"
            test.write_bytes(b"DDC test")
            vault.add(test)
            window.refresh()
            window.entry.setText(vault.token())
            window.check()
            vault.export("demo.txt", folder / "out", window.entry.text())
            if (folder / "out").read_bytes() != test.read_bytes() or window.files.count() != 1:
                return 2
            window.grab()
            QTimer.singleShot(150, app.quit)
        else:
            window.show()
        return app.exec()
    finally:
        vault.close()
        if smoke:
            tmp.cleanup()


if __name__ == "__main__":
    sys.exit(main())
