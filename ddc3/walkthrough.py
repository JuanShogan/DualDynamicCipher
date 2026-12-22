"""Opt-in Windows walkthrough of the production pages with isolated test data."""
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QSettings, QTimer, Qt
from .i18n import LANGS

# Public reference vector from tag v2.0.0, not a user key.
V2 = bytes.fromhex(
    "44444332000102030405060708090a0b0c0d0e0f0000000000000017e551dba1"
    "de8b22933e5850a28b12cc4e0671fcd4a0fc1e089f4000d6240d32f23674a5aa"
    "60a130e1a872d46a488fe03a9e58069c8838f2cf8872836828147f9a69f006869890d7")
PASSWORD = "Walkthrough sample only"


def check(condition, label):
    if not condition:
        raise RuntimeError(label)


def run(app, base):
    root = Path.cwd()
    evidence = Path(tempfile.mkdtemp(prefix="DDC3-review-", dir=root))
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            class Viewer(base):
                def confirm_encryption(self, values):
                    return values["files"] == ["sample.bin"] and values["1"] in (
                        "Password", "Windows", "Portable") and values["keys"] == "Keys"

                def closeEvent(self, event):
                    if self.job or self.detect:
                        return super().closeEvent(event)
                    super().closeEvent(event)
                    app.exit(2)

            settings = QSettings(str(Path(tmp)/"demo.ini"), QSettings.IniFormat)
            settings.setValue("locale", "en_US")
            w = Viewer(settings)
            w.setWindowTitle("DualDynamicCipher 3.1   /   Walkthrough")
            w.setWindowFlag(Qt.WindowDoesNotAcceptFocus)
            w.setAttribute(Qt.WA_TransparentForMouseEvents)
            w.setWindowFlag(Qt.WindowMaximizeButtonHint, False)
            w.setAcceptDrops(False)
            for control in w.lists:
                control.setAcceptDrops(False)
            w.show()
            events = []
            steps = exercise(w, evidence, events)

            def advance():
                try:
                    delay = next(steps)
                except StopIteration:
                    (evidence/"verified.json").write_text(json.dumps(events, indent=2))
                    app.exit(0)
                except Exception as error:
                    (evidence/"failure.txt").write_text(str(error), encoding="utf8")
                    app.exit(1)
                else:
                    QTimer.singleShot(delay, advance)

            QTimer.singleShot(1200, advance)
            result = app.exec()
            for thread in (w.job, w.detect):
                if thread:
                    thread.requestInterruption()
                    thread.wait()
            w.dash.stop()
            return result
        finally:
            os.chdir(root)


def exercise(w, evidence, events):
    def visit(index):
        w.nav[index].click()
        check(w.stack.currentIndex() == index, "navigation")

    def capture(title, **details):
        check(w.grab().save(str(evidence/(title+".png"))), "capture")
        events.append(dict(step=title, page=w.stack.currentIndex(),
                           locale=w.lang.code, **details))

    def action(kind, expected="done", dest=""):
        w.submit(kind, dest)
        while w.job:
            yield 25
        check(w.result[0] == expected, f"{kind}: {w.result[0]}")

    def field(key, value):
        w.inputs[key].setText(str(value))

    def select(data, mode, fmt="DDC3"):
        visit(2)
        w.lists[1].add_paths([str(data)])
        while w.detect:
            yield 25
        check(w.detected == (fmt,mode), "format detection")
        field("2","Restored")
        field("key","")
        field("name","")

    def verify(name, expected):
        path = Path("Restored")/name
        check(path.read_bytes() == expected, "content mismatch")
        return hashlib.sha256(expected).hexdigest()

    def reading():
        slot,n = w.dash.data[:2]
        check(n == 32 + slot % 97 and abs(time.time_ns()//10_000_000-slot) < 100,
              "round or length")
        return slot,n

    paths = ("Password","Windows","Portable")
    for folder in (*paths,"Keys","Restored","Backups"):
        Path(folder).mkdir()
    sample = os.urandom(2**20 + 137)
    Path("sample.bin").write_bytes(sample)
    visit(0)
    start = reading()
    capture("01-home", round=start[0], length=start[1])
    yield 1700
    field("keys","Keys")
    w.lists[0].add_paths(["sample.bin"])
    for mode, folder in enumerate(paths,1):
        visit(1)
        field("1",folder)
        w.combo.setCurrentIndex(mode-1)
        if mode==1:
            field("pw",PASSWORD)
            field("again",PASSWORD)
        yield 900
        yield from action("encrypt","backup" if mode==3 else "done")
        data, = Path(folder).glob("*.ddc")
        seed = w.dash.worker.seed
        check(seed and w.auth=="untested", "encryption status")
        capture(f"0{2*mode}-encrypt-{folder}")
        yield 1300
        yield from select(data,mode)
        name = folder+".bin" if mode!=1 else "sample.bin"
        if mode==1:
            field("open","Incorrect test password")
            yield from action("decrypt","invalid")
            check(not (Path("Restored")/name).exists(), "wrong password published")
            capture("02b-wrong-password")
            yield 1300
            field("open",PASSWORD)
        else:
            field("name",name)
        if mode==3:
            key = Path("Keys")/data.with_suffix(".ddk").name
            field("key",key)
        yield 700
        yield from action("decrypt")
        check(seed==w.dash.worker.seed and w.auth=="passok", "seed mismatch")
        capture(f"0{2*mode+1}-decrypt-{folder}", sha256=verify(name,sample))
        yield 1400
        visit(5)
        yield from action("check")
        expected = {k: "passok" for k in w.checks}
        if mode == 3:
            expected["protection"] = "warning"
        check(w.report == expected, "mode diagnostics")
        check(w.portable_notice.isVisible() == (mode == 3), "portable warning")
        capture(f"0{2*mode+1}b-security-{folder}", checks=w.report)
        yield 1600

    visit(3)
    first = reading()
    capture("08-dynamic", round=first[0], length=first[1])
    yield 1550
    last = reading()
    check(last[0]>first[0] and len(w.dash.history)>1, "round did not advance")
    capture("09-dynamic", round=last[0], length=last[1])
    visit(4)
    field("vk",key)
    field("vo","Backups")
    yield from action("import")
    check(w.vault_info[:2]==(key.stem,3),"import")
    capture("10-vault")
    yield 1200
    yield from action("export")
    backup = Path(w.result[1])
    check(backup.read_bytes()==key.read_bytes(),"backup")
    capture("10b-backup")
    yield 1100
    field("new",PASSWORD)
    field("repeat",PASSWORD)
    yield from action("protect")
    wrapped = Path(w.result[1])
    check(w.inputs["vk"].text()==str(wrapped) and w.vault_info[1]==1,"vault selection")
    capture("11-vault-protected")
    yield 1500
    yield from select(data,3)
    field("key",backup)
    field("name","copy.bin")
    yield from action("decrypt")
    capture("11b-unlock-copy",sha256=verify("copy.bin",sample))
    yield 1100
    field("key",wrapped)
    field("name","backup.bin")
    field("open","Wrong test passphrase")
    yield from action("decrypt","invalid")
    check(not Path("Restored/backup.bin").exists(), "wrong backup password published")
    capture("11c-reject-backup")
    yield 1100
    field("open",PASSWORD)
    field("name","backup.bin")
    yield from action("decrypt")
    capture("12-unlock-backup",sha256=verify("backup.bin",sample))
    yield 1300
    visit(5)
    yield from action("check")
    check(w.report["protection"]=="warning" and w.report["integrity"]=="passok"
          and "fail" not in w.report.values(),"diagnostics")
    yield from action("report",dest="checks.json")
    raw = Path("checks.json").read_text()
    report = json.loads(raw)
    check(report["checks"] == w.report and report["version"] == "3.1.0", "report")
    check(report["details"]["protection"]["status"] == "WARNING"
          and report["details"]["integrity"]["status"] == "PASS", "report status")
    check(not any(value in raw for value in (PASSWORD,key.stem,key.read_bytes().hex())),
          "sensitive report field")
    capture("13-security",checks=w.report)
    yield 1800
    visit(6)
    worker = w.dash.worker
    active = worker.seed
    for index, code in enumerate(LANGS):
        w.languages.setCurrentIndex(index)
        yield 800
        check(w.lang.code==code and w.dash.worker is worker and worker.seed is active
              and w.nav[1].text()==w.t("encrypt") and w.t("encrypt")!="encrypt","locale")
        capture("14-"+code,round=reading()[0])
    w.languages.setCurrentIndex(list(LANGS).index("en_US"))
    visit(7)
    capture("15-about")
    yield 1600
    Path("v2.ddc").write_bytes(V2)
    Path("v2.ddk").write_bytes(b"DDK2"+bytes(range(16))+bytes(range(32)))
    yield from select(Path("v2.ddc"),3,"DDC2")
    field("key","v2.ddk")
    field("name","legacy.txt")
    yield 1100
    yield from action("decrypt")
    capture("16-DDC2",sha256=verify("legacy.txt",b"Public DDC2 test vector"))
    check(Path("sample.bin").read_bytes()==sample, "original changed")
    yield 2100
