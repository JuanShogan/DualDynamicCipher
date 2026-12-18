import os
import sys
import tempfile
import time
from pathlib import Path

import win32api
import win32process
from PySide6.QtCore import QThread, QTimer, Signal, Qt
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLineEdit, QPushButton, QLabel, QFileDialog, QProgressBar, QMessageBox)

from pair import encrypt, decrypt, inspect_pair, dynamic

STYLE = """
QWidget {background:#101923;color:#edf5fa;font: 15px 'Segoe UI'}
QLabel#title {font-size:25px;font-weight:700}
QLabel#muted {color:#abc0d2}
QLabel#code {font:bold 19px Consolas;color:#65e5cd;background:#172737;padding:16px;border-radius:9px}
QLineEdit {background:#192736;border:1px solid #354c60;border-radius:7px;padding:10px}
QLineEdit:focus {border-color:#55dbc0}
QPushButton,QTabBar::tab {background:#263d50;padding:10px 20px;border-radius:7px;margin-right:3px}
QPushButton:hover {background:#385971}
QPushButton#primary,QTabBar::tab:selected {background:#55dbc0;color:#092825;font-weight:bold}
QTabWidget::pane {border:0}
QProgressBar {background:#293c4c;border:none;border-radius:4px;max-height:9px}
QProgressBar::chunk {background:#55dbc0;border-radius:4px}
"""


class FileBox(QLineEdit):
    def dragEnterEvent(self, e):
        urls = e.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        self.dragEnterEvent(e)

    def dropEvent(self, e):
        self.setText(e.mimeData().urls()[0].toLocalFile())
        e.acceptProposedAction()


class Job(QThread):
    progress = Signal(int)

    def __init__(self, index, paths):
        super().__init__()
        self.index, self.paths, self.error = index, paths, None

    def run(self):
        try:
            (encrypt, decrypt)[self.index](*self.paths, self.progress.emit)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


def label(text, style="muted"):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    item.setObjectName(style)
    item.setWordWrap(True)
    return item


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DualDynamicCipher  /  File encryption")
        self.resize(880, 630)
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(14)
        layout.addWidget(label("DualDynamicCipher    /    File encryption", "title"))
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.fields = []
        self.seed = self.job = None
        for i, (name, hint, names) in enumerate([
            ("Encrypt", "Drop a file or browse. Store the key separately. A lost key cannot be recovered.",
             ["Original file", "Encrypted file   .ddc", "Key file   .ddk"]),
            ("Decrypt", "Choose a matching pair. Keep the original extension. Decryption verifies every chunk.",
             ["Encrypted file   .ddc", "Key file   .ddk", "Restore to a new file"])]):
            box = self.page(name)
            box.addWidget(label(hint))
            for j, title in enumerate(names):
                box.addWidget(label(title, "normal"))
                row = QHBoxLayout()
                field = FileBox()
                field.setPlaceholderText("Drop a file here" if j <= i else "Choose a new destination")
                self.fields.append(field)
                row.addWidget(field)
                button = QPushButton("Browse" if j <= i else "Save as")
                button.clicked.connect(lambda _, n=i*3+j: self.choose(n))
                row.addWidget(button)
                box.addLayout(row)
            button = QPushButton(["Encrypt and create key", "Verify and decrypt"][i])
            button.setObjectName("primary")
            button.clicked.connect(lambda _, idx=i: self.start(idx))
            box.addWidget(button)
            box.addStretch()
        box = self.page("Monitor")
        self.pair = label("")
        self.round = label("", "title")
        self.lock = label("", "code")
        self.lock.setMinimumHeight(142)
        self.lock.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.resources = label("")
        for widget in (self.pair, self.round, self.lock, self.resources,
                       label("10 ms per round   /   100 logical rounds per second   /   256-bit verification key hidden"),
                       label("The display samples the clock every 50 ms. Files stay unchanged. Clock rollback can repeat rounds.")):
            box.addWidget(widget)
        box.addStretch()
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.status = label("Ready   ·   AES-256-GCM   /   HKDF-SHA-256   /   DDC2")
        layout.addWidget(self.bar)
        layout.addWidget(self.status)
        self.fields[0].textChanged.connect(self.defaults)
        self.fields[3].textChanged.connect(self.restore_name)
        for field in self.fields[3:5]:
            field.textChanged.connect(self.validate)
        self.prev = time.monotonic(), time.process_time()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_state)
        self.timer.start(50)
        self.tabs.currentChanged.connect(self.validate)
        for field in self.fields:
            field.textChanged.connect(lambda: self.bar.setValue(0))
        self.signature = None
        self.validate()

    def page(self, name):
        page = QWidget()
        self.tabs.addTab(page, name)
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 18, 0, 8)
        box.setSpacing(10)
        return box

    def defaults(self, path):
        for i, ext in enumerate((".ddc", ".ddk"), 1):
            self.fields[i].setText(path + ext if path else "")

    def restore_name(self, path):
        p = Path(path)
        self.fields[5].setText(str(p.with_name("restored-" + p.stem)) if p.name else "")

    def choose(self, n):
        save = n in (1, 2, 5)
        ext = {1:".ddc", 2:".ddk", 3:".ddc", 4:".ddk"}.get(n, "")
        dialog = QFileDialog.getSaveFileName if save else QFileDialog.getOpenFileName
        path = dialog(self, "Choose a new file" if save else "Open file", self.fields[n].text(),
                      "DDC (*" + ext + ")" if ext else "All files (*)",
                      options=QFileDialog.DontUseNativeDialog)[0]
        if path:
            self.fields[n].setText(path + (ext if save and not path.lower().endswith(ext) else ""))

    def identity(self):
        try:
            return tuple((s.st_size, s.st_mtime_ns, s.st_ino) for s in
                         (Path(f.text()).stat() for f in self.fields[3:5] if f.text()))
        except OSError:
            return None

    def validate(self):
        self.signature = self.identity()
        self.seed = None
        a, b = (x.text() for x in self.fields[3:5])
        msg = "Waiting for a pair   ·   Select a .ddc and .ddk on the Decrypt tab"
        if a and b:
            try:
                self.seed = inspect_pair(a, b)
                msg = "Header verified   ·   Decryption checks each chunk"
            except Exception as exc:
                msg = "Pair check failed   ·   " + str(exc)
        self.pair.setText(msg)
        self.bar.setVisible(self.tabs.currentIndex() != 2)
        if self.tabs.currentIndex() == 2:
            self.status.setText("Anyone with both files can decrypt them. The displayed lock is informational.")
        elif self.tabs.currentIndex() == 1:
            self.status.setText(msg)
        elif not self.job:
            self.status.setText("Ready   ·   AES-256-GCM   /   HKDF-SHA-256   /   DDC2")
        self.update_state()

    def update_state(self):
        now, cpu = time.monotonic(), time.process_time()
        elapsed = now - self.prev[0]
        if elapsed >= 1:
            if self.tabs.currentIndex() == 2 and self.identity() != self.signature:
                self.validate()
                return
            mem = win32process.GetProcessMemoryInfo(win32api.GetCurrentProcess())["WorkingSetSize"]
            usage = 100 * (cpu - self.prev[1]) / elapsed / (os.cpu_count() or 1)
            self.resources.setText(f"Process CPU   {usage:.2f}%        Working set   {mem / 1048576:.1f} MiB")
            self.prev = now, cpu
        if self.seed is None:
            self.round.setText("No matching pair loaded")
            self.lock.setText("—")
        elif self.tabs.currentIndex() == 2:
            slot, code, _ = dynamic(self.seed)
            self.round.setText(f"Round {slot:,}    /    {len(code)} characters")
            self.lock.setText("\n".join(code[i:i+40] for i in range(0, len(code), 40)))

    def start(self, idx):
        paths = [x.text() for x in self.fields[idx*3:idx*3+3]]
        if not all(paths):
            self.status.setText("Complete all file paths")
            return
        if not idx and QMessageBox.question(self, "Confirm encryption", "Keep the original and create two new files?\n" +
                "\n".join(paths)) != QMessageBox.Yes:
            return
        self.bar.setValue(0)
        self.status.setText("Preparing files...")
        self.job = Job(idx, paths)
        self.tabs.setEnabled(False)
        self.job.progress.connect(self.progress)
        self.job.finished.connect(self.finish)
        self.job.start()

    def progress(self, value):
        self.bar.setValue(value)
        self.status.setText(f"Processing   ·   {value}%")

    def finish(self):
        job = self.job
        self.job = None
        self.tabs.setEnabled(True)
        if job.error:
            self.bar.setValue(0)
            self.validate()
            self.status.setText("Operation failed   ·   " + job.error)
        elif job.index == 0:
            self.fields[3].setText(job.paths[1])
            self.fields[4].setText(job.paths[2])
            self.validate()
            self.bar.setValue(100)
            self.status.setText("Both files created   ·   " + self.pair.text())
        else:
            self.status.setText("All chunks verified. Restored to " + job.paths[2])
        job.deleteLater()

    def closeEvent(self, e):
        if self.job:
            e.ignore()
            self.status.setText("Wait for the current task to finish before closing.")
        else:
            e.accept()


def main():
    if set(sys.argv) & {"--legacy", "--demo", "--resume-demo"}:
        import legacy
        return legacy.main()
    app = QApplication(sys.argv)
    w = Window()
    if "--self-test" in sys.argv:
        with tempfile.TemporaryDirectory() as d:
            src, a, b, out = [Path(d)/n for n in ("test.bin","a.ddc","b.ddk","out")]
            src.write_bytes(os.urandom(1200000))
            encrypt(src, a, b)
            for f, p in zip(w.fields[3:], (a, b, out)):
                f.setText(str(p))
            w.tabs.setCurrentIndex(2)
            w.update_state()
            w.grab()
            decrypt(a, b, out)
            return int(not w.seed or out.read_bytes() != src.read_bytes())
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
