import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QSettings, Signal
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QFrame, QScrollArea,
    QStackedWidget, QPushButton, QLineEdit, QComboBox, QProgressBar, QLabel, QListWidget,
    QFileDialog, QMessageBox
)

from .i18n import Translator, LANGS
from .dynamic_engine import Dashboard
from .jobs import Job

PAGES = "home encrypt decrypt dynamic vault center settings about".split()
MODES = ["password", "windows", "portable"]


class DropList(QListWidget):
    changed = Signal()

    def __init__(self, multi):
        super().__init__()
        self.multi = multi
        self.setAcceptDrops(True)
        self.setFixedHeight(86 if multi else 52)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and all(u.isLocalFile() for u in e.mimeData().urls()):
            e.acceptProposedAction()

    dragMoveEvent = dragEnterEvent

    def dropEvent(self, e):
        self.add_paths([u.toLocalFile() for u in e.mimeData().urls()])
        e.acceptProposedAction()

    def add_paths(self, paths):
        if not paths:
            return
        if not self.multi:
            self.clear()
            paths = paths[:1]
        known = self.paths()
        for path in paths:
            if path not in known:
                self.addItem(path)
                known.append(path)
        self.changed.emit()

    def paths(self):
        return [self.item(i).text() for i in range(self.count())]


class Window(QWidget):
    def __init__(self, settings=None):
        super().__init__()
        self.setObjectName("root")
        self.setWindowTitle("DualDynamicCipher 3.1")
        self.resize(1280, 800)
        self.setMinimumSize(860, 560)
        self.setStyleSheet(Path(__file__).with_name("theme.qss").read_text("utf8"))
        self.lang = Translator(settings or QSettings("DualDynamicCipher", "DDC3"))
        self.t = self.lang.text
        self.bindings, self.nav, self.inputs = [], [], {}
        self.job = self.detect = None
        self.result = ("ready", "")
        self.auth, self.mode, self.fmt = "untested", None, "DDC3"
        self.detected, self.vault_info, self.report = None, None, {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        sidebar = QWidget(objectName="sidebar")
        sidebar.setFixedWidth(222)
        layout.addWidget(sidebar)
        bar = QVBoxLayout(sidebar)
        bar.setContentsMargins(16, 24, 16, 20)
        bar.setSpacing(5)
        bar.addWidget(QLabel("DUALDYNAMICCIPHER", objectName="brand"))
        self.stack = QStackedWidget()
        for n, key in enumerate(PAGES):
            if n in (0, 3, 4, 6):
                bar.addSpacing(12)
                bar.addWidget(self.label({0:"overview",3:"engine",4:"security",6:"system"}[n], "caption"))
            btn = self.button(key, lambda _, i=n: self.goto(i), "nav")
            btn.setCheckable(True)
            self.nav.append(btn)
            bar.addWidget(btn)
        bar.addStretch()
        bar.addWidget(QLabel("DDC 3.1.0", objectName="muted"))
        self.light = QLabel(wordWrap=True,objectName="green")
        bar.addWidget(self.light)
        body = QVBoxLayout()
        layout.addLayout(body, 1)
        body.setContentsMargins(24, 16, 24, 14)
        body.addWidget(self.stack, 1)
        self.pages = [self.page(k if k != "home" else "dashboard") for k in PAGES]
        self.forms()
        self.dash = Dashboard(self)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.hide()
        body.addWidget(self.progress)
        line = QHBoxLayout()
        self.status = QLabel()
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        line.addWidget(self.status, 1)
        self.cancel = self.button("cancel", self.stop)
        self.cancel.hide()
        line.addWidget(self.cancel)
        body.addLayout(line)
        self.goto(0)
        self.translate()
        self.dash.start()

    def label(self, key, style=""):
        obj = QLabel(objectName=style)
        obj.setWordWrap(True)
        obj.setTextFormat(Qt.PlainText)
        self.bindings.append((obj.setText, key))
        return obj

    def button(self, key, slot, style=""):
        obj = QPushButton(objectName=style)
        self.bindings.append((obj.setText, key))
        obj.clicked.connect(slot)
        return obj

    def page(self, key):
        area = QScrollArea()
        area.setWidgetResizable(True)
        wrap = QWidget()
        box = QVBoxLayout(wrap)
        box.setAlignment(Qt.AlignTop)
        box.setContentsMargins(2, 4, 10, 4)
        box.setSpacing(14)
        box.addWidget(self.label(key, "title"))
        area.setWidget(wrap)
        self.stack.addWidget(area)
        return box

    def card(self, parent):
        frame = QFrame(objectName="card")
        box = QVBoxLayout(frame)
        box.setContentsMargins(18, 10, 18, 10)
        box.setSpacing(10)
        parent.addWidget(frame)
        return box

    def row(self, box, *widgets):
        row = QHBoxLayout()
        for widget in widgets:
            row.addWidget(widget)
        box.addLayout(row)
        return row

    def field(self, box, name, key, kind="file"):
        edit = QLineEdit()
        self.inputs[name] = edit
        self.bindings.append((edit.setPlaceholderText, key))
        if kind == "secret":
            edit.setEchoMode(QLineEdit.Password)
            box.addWidget(edit)
        elif kind == "text":
            box.addWidget(edit)
        else:
            def choose():
                if kind == "folder":
                    p = QFileDialog.getExistingDirectory(self, self.t(key))
                else:
                    p = QFileDialog.getOpenFileName(self, self.t(key))[0]
                if p:
                    edit.setText(p)
            self.row(box, edit, self.button(key, choose))
        return edit

    def forms(self):
        self.lists = []
        for i in (1, 2):
            box = self.card(self.pages[i])
            files = DropList(i == 1)
            self.lists.append(files)
            self.row(box, self.label("drop"), self.button("browse", lambda _, n=i:self.pick(n)),
                     self.button("clear", lambda _, f=files: self.clear_list(f)))
            box.addWidget(files)
            self.field(box, str(i), "output", "folder")
            if i == 1:
                self.combo = QComboBox()
                self.combo.addItems(MODES)
                box.addWidget(self.combo)
                self.portable = QWidget()
                section = QVBoxLayout(self.portable)
                section.setContentsMargins(0, 0, 0, 0)
                self.field(section, "keys", "keyfolder", "folder")
                section.addWidget(self.label("backup", "warn"))
                box.addWidget(self.portable)
                self.passwords = QWidget()
                section = QVBoxLayout(self.passwords)
                section.setContentsMargins(0, 0, 0, 0)
                self.field(section, "pw", "pass", "secret").textChanged.connect(self.strength)
                self.field(section, "again", "confirm", "secret")
                self.hint = QLabel(objectName="muted")
                section.addWidget(self.hint)
                box.addWidget(self.passwords)
                self.combo.currentIndexChanged.connect(self.mode_change)
                self.mode_change()
                box.addWidget(self.button("encrypt", lambda:self.submit("encrypt"), "go"))
            else:
                self.ident = QLabel(wordWrap=True,objectName="cyan")
                box.addWidget(self.ident)
                files.changed.connect(self.probe)
                self.field(box,"key","key")
                self.field(box,"open","pass","secret")
                self.field(box,"name","restore","text")
                self.row(box,self.button("decrypt",lambda:self.submit("decrypt"),"go"),
                         self.button("recover",lambda:self.submit("recover")))
        box = self.card(self.pages[4])
        box.addWidget(self.label("backup","warn"))
        self.field(box,"vk","key").textChanged.connect(self.clear_vault)
        self.field(box,"vp","pass","secret")
        self.vinfo = QLabel()
        self.vinfo.setWordWrap(True)
        box.addWidget(self.vinfo)
        box.addWidget(self.button("import",lambda:self.submit("import")))
        self.field(box,"vo","output","folder")
        self.field(box,"new","newpass","secret")
        self.field(box,"repeat","confirm","secret")
        self.row(box,self.button("protect",lambda:self.submit("protect"),"go"),
                 self.button("export",lambda:self.submit("export")))
        box = self.card(self.pages[5])
        self.checks = {}
        for k in "aes hkdf nonce hmac protection acl integrity compat environment argon dependencies".split():
            val = QLabel()
            self.row(box,self.label(k),val)
            val.setAlignment(Qt.AlignRight)
            self.checks[k] = val
        self.portable_notice = self.label("portable_notice", "warn")
        box.addWidget(self.portable_notice)
        self.row(box,self.button("check",lambda:self.submit("check"),"go"),
                 self.button("report",self.save_report))
        box = self.card(self.pages[6])
        box.addWidget(self.label("language"))
        self.languages = QComboBox()
        self.languages.addItems(list(LANGS.values()))
        self.languages.setCurrentIndex(list(LANGS).index(self.lang.code))
        self.languages.currentIndexChanged.connect(self.translate)
        box.addWidget(self.languages)
        box = self.card(self.pages[7])
        box.addWidget(QLabel("DualDynamicCipher 3.1.0   /   Professional Security Edition",wordWrap=True,objectName="brand"))
        box.addWidget(QLabel("JuanShogan   ·   MIT   ·   AES-256-GCM   /   Argon2id   /   HKDF-SHA-256",wordWrap=True))
        box.addWidget(self.label("notice","warn"))
        box.addWidget(self.label("explain"))

    def goto(self, index):
        for i, btn in enumerate(self.nav):
            btn.setChecked(i == index)
        self.stack.setCurrentIndex(index)

    def mode_change(self):
        self.portable.setVisible(self.combo.currentIndex()==2)
        self.passwords.setVisible(self.combo.currentIndex()==0)
        self.strength()

    def strength(self):
        n = len(self.inputs["pw"].text()) if self.inputs["pw"].text().strip() else 0
        self.hint.setText(self.t("short" if n < 12 else "long" if n >= 16 else "medium"))

    def pick(self, i):
        paths = (QFileDialog.getOpenFileNames(self)[0] if i==1 else
                 [QFileDialog.getOpenFileName(self)[0]])
        self.lists[i-1].add_paths(list(filter(None,paths)))

    def clear_list(self, files):
        files.clear()
        files.changed.emit()

    def clear_vault(self):
        self.vault_info = None
        self.vinfo.clear()

    def probe(self):
        self.detected = None
        self.ident.clear()
        paths = self.lists[1].paths()
        if paths and not self.detect:
            self.detect = Job("identify", {"path":paths[0]})
            self.detect.finished.connect(self.probed)
            self.detect.start()

    def probed(self):
        job, self.detect = self.detect, None
        job.deleteLater()
        if self.lists[1].paths() != [job.params["path"]]:
            self.probe()
            return
        self.detected = job.value or ("?",0)
        self.refresh()

    def translate(self, *_):
        code = list(LANGS)[self.languages.currentIndex()]
        if code != self.lang.code:
            self.lang.switch(code)
        for setter,key in self.bindings:
            setter(self.t(key))
        for i,key in enumerate(MODES):
            self.combo.setItemText(i,self.t(key))
        self.strength()
        self.refresh()
        self.dash.update_log()
        self.dash.render()

    def refresh(self):
        if self.detected:
            fmt,mode = self.detected
            self.ident.setText(fmt+"  /  "+self.t(MODES[mode-1] if mode else "format"))
        if self.vault_info:
            uid,mode,state = self.vault_info
            self.vinfo.setText(f"ID  {uid}   /   {self.t(MODES[mode-1])}   /   {self.t(state)}")
        self.portable_notice.setVisible(self.report.get("protection") == "warning")
        for k,obj in self.checks.items():
            status = self.report.get(k,"untested")
            obj.setText(self.t(status))
            obj.setStyleSheet("color:"+{"passok":"#00FF88","warning":"#FFB020","fail":"#FF4545"}.get(status,"#888888"))
        code,detail = self.result
        self.status.setText(self.t(code)+"  "+detail)

    def save_report(self):
        p = QFileDialog.getSaveFileName(self,self.t("report"),"DDC3-report.json")[0]
        if p:
            self.submit("report",p)

    def confirm_encryption(self, values):
        return QMessageBox.question(self,self.t("encrypt"),
            self.t("ask")+"  "+str(len(values["files"]))+"\n"+values["1"]) == QMessageBox.Yes

    def submit(self, action, dest=""):
        if self.job:
            return
        fields = {
            "encrypt": ("1","keys","pw","again"),
            "decrypt": ("2","key","open","name"),
            "recover": ("key","open"),
            "import": ("vk","vp"),
            "export": ("vk","vp","vo"),
            "protect": ("vk","vp","vo","new","repeat")
        }.get(action, ())
        values = {k:self.inputs[k].text() for k in fields}
        values.update(mode=self.combo.currentIndex()+1, files=self.lists[0].paths(),
                      encrypted=self.lists[1].paths(), dest=dest, auth=self.auth, protection=self.mode)
        if action=="encrypt":
            if values["mode"]!=1:
                values["pw"] = values["again"] = ""
            if not self.confirm_encryption(values):
                return
        if action in ("import","export","protect"):
            self.clear_vault()
        if action in ("check","report"):
            self.report = {}
        if action in ("encrypt","decrypt","recover"):
            self.auth, self.mode = "untested", None
            self.report = {}
        self.job = Job(action,values)
        for field in fields:
            edit = self.inputs[field]
            if edit.echoMode()==QLineEdit.Password:
                edit.clear()
        for i in (1,2,4,5):
            self.stack.widget(i).setEnabled(False)
        self.cancel.setVisible(action in ("encrypt","decrypt","recover"))
        self.progress.setValue(0)
        self.progress.show()
        self.job.progress.connect(self.progress.setValue)
        self.job.finished.connect(self.finished)
        self.result = ("working","")
        self.refresh()
        self.job.start()

    def stop(self):
        if self.job:
            self.job.requestInterruption()

    def finished(self):
        job, self.job = self.job, None
        self.progress.hide()
        self.cancel.hide()
        for i in (1,2,4,5):
            self.stack.widget(i).setEnabled(True)
        code, detail = job.error or "done", ""
        if job.error:
            if job.action in ("decrypt","recover") and code in ("damaged","badkey","invalid"):
                self.auth = "fail"
            if job.completed:
                detail = self.t("completed")+" "+str(job.completed)
        elif job.action in ("encrypt","decrypt","recover"):
            detail, seed, self.mode, self.fmt = job.value
            self.dash.set_seed(seed)
            self.auth = "passok" if job.action!="encrypt" else "untested"
            if job.action=="encrypt" and self.mode==3:
                code = "backup"
        elif job.action in ("import","export","protect"):
            info, detail = job.value
            if job.action=="protect":
                # The selected key remains unchanged. Only the new copy is wrapped.
                self.inputs["vk"].setText(detail)
            self.vault_info = info
        elif job.action in ("check","report"):
            self.report = job.value
        self.result = code,detail
        self.status.setStyleSheet("color:"+("#FF4545" if job.error else "#FFB020" if code=="backup" else "#00FF88"))
        self.refresh()
        job.deleteLater()

    def closeEvent(self,event):
        if self.job or self.detect:
            event.ignore()
            self.stop()
            return
        self.dash.stop()
        event.accept()


def main():
    app = QApplication(sys.argv)
    demo = "--self-test" in sys.argv
    if "--walkthrough" in sys.argv:
        from .walkthrough import run
        return run(app, Window)
    w = Window()
    w.show()
    if demo:
        from .smoke import Smoke
        smoke = Smoke(w, app)
        smoke.start()
        QTimer.singleShot(30000, lambda: app.exit(3))
    code = app.exec()
    w.dash.stop()
    return code


if __name__ == "__main__":
    sys.exit(main())
