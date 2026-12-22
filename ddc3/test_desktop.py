import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import xml.etree.ElementTree as ET
from PySide6.QtCore import QMimeData, QUrl, QPointF, QSettings, Qt
from PySide6.QtGui import QDragEnterEvent,QDropEvent,QDragMoveEvent
from PySide6.QtTest import QTest
from .app import QApplication, Window, QMessageBox
from .i18n import match, LANGS
from . import file_operations as files


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name)
        self.settings=QSettings(str(self.p/"settings.ini"),QSettings.IniFormat)
        self.w=Window(self.settings)
        self.w.show()
        self.addCleanup(self.close)
        self.src=self.p/"test.bin"
        self.src.write_bytes(b"hello")
        self.wait(lambda:self.w.dash.data is not None)

    def close(self):
        self.wait(lambda:not self.w.job and not self.w.detect)
        self.w.close()
        self.app.processEvents()

    def wait(self,predicate):
        for _ in range(1200):
            if predicate():
                return
            QTest.qWait(10)
        self.fail("UI timeout")

    def test_layout_locales(self):
        self.assertEqual(match("fr_CA"),"fr_FR")
        self.assertEqual(match("it_IT"),"en_US")
        worker=self.w.dash.worker
        before=self.w.dash.data[0]
        for i,code in enumerate(LANGS):
            self.w.languages.setCurrentIndex(i)
            self.assertEqual(self.w.lang.code,code)
            # Checked-in Qt catalogs only.
            entries=ET.parse(Path(__file__).parent/"translations"/f"ddc_{code}.ts")  # nosec B314
            for m in entries.findall(".//message"):
                self.assertEqual(self.w.t(m.findtext("source")),m.findtext("translation"))
            for size in ((1024,680),(1280,800)):
                self.w.resize(*size)
                for j,btn in enumerate(self.w.nav):
                    btn.click()
                    self.app.processEvents()
                    self.assertEqual(self.w.stack.currentIndex(),j)
                    self.assertEqual(self.w.stack.currentWidget().horizontalScrollBar().maximum(),0,(code,j,size,self.w.width()))
        self.assertIs(worker,self.w.dash.worker)
        self.wait(lambda:self.w.dash.data[0]>before)
        self.assertEqual(self.settings.value("locale"),"ru_RU")

    def test_drag_batch_verify_and_error(self):
        w=self.w
        w.goto(1)
        second=self.p/"two"
        second.write_bytes(b"second")
        mime=QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(p)) for p in (self.src,second)])
        for kind in (QDragEnterEvent,QDragMoveEvent,QDropEvent):
            e=kind(QPointF(10,10),Qt.CopyAction,mime,Qt.LeftButton,Qt.NoModifier)
            self.app.sendEvent(w.lists[0].viewport(),e)
            self.assertTrue(e.isAccepted())
        w.inputs["1"].setText(str(self.p))
        w.inputs["keys"].setText(str(self.p))
        w.combo.setCurrentIndex(2)
        with patch.object(QMessageBox,"question",return_value=QMessageBox.Yes):
            w.submit("encrypt")
        self.wait(lambda:not w.job)
        self.assertEqual(w.result[0],"backup")
        encrypted=list(self.p.glob("*.ddc"))
        self.assertEqual(len(encrypted),2)
        d=encrypted[0]
        w.lists[1].add_paths([str(d)])
        self.wait(lambda:not w.detect)
        self.assertEqual(w.detected,("DDC3",3))
        w.goto(2)
        w.inputs["key"].setText(str(d.with_suffix(".ddk")))
        w.inputs["2"].setText(str(self.p))
        w.submit("decrypt")
        self.wait(lambda:not w.job)
        self.assertEqual(w.result[0],"exists")
        self.assertIn(w.t("exists"),w.status.text())
        w.inputs["name"].setText("copy")
        w.submit("decrypt")
        self.wait(lambda:not w.job)
        self.assertEqual(w.auth,"passok")
        self.assertIn((self.p/"copy").read_bytes(),(b"hello",b"second"))
        seed=w.dash.worker.seed
        w.languages.setCurrentIndex(3)
        self.assertIs(seed,w.dash.worker.seed)

    def test_switch_during_task_and_cancel(self):
        import threading
        w=self.w
        w.inputs["1"].setText(str(self.p))
        w.lists[0].add_paths([str(self.src)])
        w.inputs["pw"].setText("temporary sample")
        w.inputs["again"].setText("temporary sample")
        gate=threading.Event()
        started=threading.Event()
        original=files.fmt.encode
        def hold(*args):
            started.set()
            gate.wait(5)
            return original(*args)
        with patch.object(files.fmt,"encode",side_effect=hold),patch.object(
                QMessageBox,"question",return_value=QMessageBox.Yes):
            w.submit("encrypt")
            self.wait(started.is_set)
            task=w.job
            w.goto(6)
            w.languages.setCurrentIndex(5)
            self.assertIs(task,w.job)
            self.assertFalse(task.isInterruptionRequested())
            self.assertEqual(w.inputs["pw"].text(),"")
            w.stop()
            gate.set()
            self.wait(lambda:not w.job)
        self.assertEqual(w.result[0],"cancelled")
        self.assertFalse(list(self.p.glob("*.ddc")))
        self.assertFalse(list(self.p.glob("*.part")))

    def test_vault_and_report(self):
        w=self.w
        _,key,_=files.encrypt(self.src,self.p,3)
        w.inputs["vk"].setText(str(key))
        w.inputs["vo"].setText(str(self.p))
        for action in ("import","export","protect"):
            if action=="protect":
                for k in ("new","repeat"):
                    w.inputs[k].setText("public test password")
            w.submit(action)
            self.wait(lambda:not w.job)
            self.assertEqual(w.result[0],"done")
            self.assertIn(key.stem,w.vinfo.text())
        self.assertEqual(len(list(self.p.glob("*.ddk"))),3)
        self.assertEqual(w.inputs["vk"].text(), w.result[1])
        self.assertEqual(w.vault_info[1], 1)
        w.inputs["open"].setText("unrelated password")
        report=self.p/"report.json"
        w.submit("report",str(report))
        self.wait(lambda:not w.job)
        self.assertEqual(w.inputs["open"].text(), "unrelated password")
        self.assertNotIn("unrelated password",report.read_text())
        self.assertIn("untested",report.read_text())
        self.assertNotIn(key.stem,report.read_text())
        w.inputs["vp"].setText("wrong password")
        w.submit("import")
        self.wait(lambda:not w.job)
        self.assertEqual(w.result[0],"invalid")
        self.assertIsNone(w.vault_info)
        self.assertEqual(w.vinfo.text(),"")

    def test_portable_diagnostic(self) -> None:
        w = self.w
        w.goto(5)
        for status in ("warning", "passok", "untested"):
            w.report = {"protection": status}
            w.refresh()
            self.assertEqual(w.portable_notice.isVisible(), status == "warning")
            if status == "warning":
                for i in range(w.languages.count()):
                    w.languages.setCurrentIndex(i)
                    self.assertNotIn(w.portable_notice.text(), ("", "portable_notice"))
                    self.assertTrue(w.portable_notice.isVisible())
