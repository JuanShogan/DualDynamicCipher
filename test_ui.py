import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QDragMoveEvent
from PySide6.QtTest import QTest
from app import QApplication, Window, QMessageBox


class UITests(unittest.TestCase):
    def test_full(self):
        app = QApplication.instance() or QApplication([])
        w = Window()
        w.show()
        app.processEvents()
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "sample.bin"
            source.write_bytes(os.urandom(3000000))
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(source))])
            for kind in (QDragEnterEvent, QDragMoveEvent, QDropEvent):
                e = kind(QPointF(10, 10),
                         Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
                QApplication.sendEvent(w.fields[0], e)
                self.assertTrue(e.isAccepted(), kind)
            self.assertEqual(Path(w.fields[0].text()), source)
            with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
                w.start(0)
            for idx in (0, 1):
                for _ in range(500):
                    if w.job is None:
                        break
                    QTest.qWait(10)
                self.assertIsNone(w.job)
                self.assertEqual(w.bar.value(), 100, w.status.text())
                self.assertTrue(w.seed)
                w.tabs.setCurrentIndex(2)
                QTest.qWait(1100)
                self.assertIn("CPU", w.resources.text())
                self.assertGreaterEqual(len(w.lock.text().replace("\n","")), 32)
                if os.getenv("DDC_PREVIEW"):
                    w.grab().save(os.environ["DDC_PREVIEW"])
                if idx == 0:
                    w.tabs.setCurrentIndex(1)
                    w.start(1)
            self.assertEqual(Path(w.fields[5].text()).read_bytes(), source.read_bytes())
        w.close()
