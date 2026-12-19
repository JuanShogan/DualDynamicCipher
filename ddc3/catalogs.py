from pathlib import Path
import subprocess
import PySide6
from .i18n import LANGS

if __name__ == "__main__":
    for code in LANGS:
        ts = Path(__file__).parent / "translations" / ("ddc_" + code + ".ts")
        subprocess.run([Path(PySide6.__file__).parent/"lrelease.exe", "-silent", ts],check=True)
