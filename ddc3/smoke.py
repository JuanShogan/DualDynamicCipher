from pathlib import Path
import tempfile
from PySide6.QtCore import QThread
from . import file_operations as f
from .security_center import checks
from .i18n import LANGS


class Smoke(QThread):
    def __init__(self, window, app):
        super().__init__()
        self.window = window
        self.code = 1
        self.finished.connect(self.complete)

    def run(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            src = folder / "sample.bin"
            src.write_bytes(bytes(range(256))*4200)
            for mode in (1,2,3):
                path, key, seed = f.encrypt(src,folder,mode,"test value only")
                out, recovered = f.decrypt(path,folder,key,"test value only",str(mode))
                if recovered != seed or src.read_bytes() != out.read_bytes():
                    return
            if "fail" in checks().values():
                return
            self.code = 0

    def complete(self):
        from PySide6.QtWidgets import QApplication
        for code in LANGS:
            self.window.lang.switch(code,False)
        QApplication.exit(self.code)
