from collections import deque
import os
import time

from PySide6.QtCore import QThread, Signal, Qt, QTimer, QRectF, QDateTime, QLocale
from PySide6.QtGui import QColor, QPainter, QPen, QFont
from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QGridLayout, QPlainTextEdit
import win32api
import win32process
import pair


class Sampler(QThread):
    sample = Signal(object)

    def __init__(self):
        super().__init__()
        self.seed = None

    def run(self):
        initial = os.urandom(32)
        start = last = time.monotonic()
        cpu = time.process_time()
        use = mem = None
        while not self.isInterruptionRequested():
            now = time.monotonic()
            if now-last >= 1:
                try:
                    p = time.process_time()
                    use = (p-cpu)*100/(now-last)/(os.cpu_count() or 1)
                    cpu = p
                    mem = win32process.GetProcessMemoryInfo(win32api.GetCurrentProcess())["WorkingSetSize"]/1048576
                except Exception:
                    use = mem = None
                last = now
            t = time.time_ns()
            slot, lock, _ = pair.dynamic(self.seed or initial, t)
            self.sample.emit((slot,len(lock),t//1000000,use,mem,int(now-start),now))
            self.msleep(50)


class Ring(QWidget):
    def __init__(self, color):
        super().__init__()
        self.color = color
        self.setMinimumHeight(148)
        self.text = "—"
        self.target = self.fraction = 0

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        d = min(self.width()-12,self.height()-12,180)
        r = QRectF((self.width()-d)/2,(self.height()-d)/2,d,d)
        p.setPen(QPen(QColor("#252525"),4))
        p.drawEllipse(r)
        pen = QPen(QColor(self.color),4)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        self.fraction += (self.target-self.fraction)*0.2
        p.drawArc(r,int(-time.monotonic()*22*16)%5760,int(5760*(0.16+0.80*self.fraction)))
        font = QFont("Segoe UI")
        font.setWeight(QFont.DemiBold)
        font.setPixelSize(13 if len(self.text)>5 else 32)
        p.setFont(font)
        p.drawText(self.rect(),Qt.AlignCenter,self.text)
        p.end()


class Dashboard:
    def __init__(self, w):
        self.w = w
        self.worker = Sampler()
        self.worker.sample.connect(self.accept)
        self.history = deque(maxlen=60)
        self.data = None
        self.labels = {}
        self.rings = []
        self.timer = QTimer(w)
        self.timer.timeout.connect(self.animate)
        top = QHBoxLayout()
        w.pages[0].addLayout(top)
        for title,color,style,keys in [
            ("round","#00D9FF","cyan","interval engine updated"),
            ("lock","#39E58C","green","minimum maximum lockstatus")]:
            box = w.card(top)
            box.addWidget(w.label(title,style))
            ring = Ring(color)
            self.rings.append(ring)
            box.addWidget(ring)
            for k in keys.split():
                val = self.value(k)
                val.setAlignment(Qt.AlignRight)
                w.row(box,w.label(k,"muted"),val)
        for page in (0,3):
            if page==3:
                box = w.card(w.pages[3])
                for k in ("round","length","interval","lockstatus"):
                    w.row(box,w.label(k,"muted"),self.value(k))
            box = w.card(w.pages[page])
            box.addWidget(w.label("performance","caption"))
            grid = QGridLayout()
            for i,k in enumerate(("cpu","memory","uptime","latency")):
                grid.addWidget(w.label(k,"muted"),0,i)
                grid.addWidget(self.value(k,"value"),1,i)
                grid.setColumnStretch(i,1)
            box.addLayout(grid)
        box = w.card(w.pages[0])
        box.addWidget(w.label("security","caption"))
        grid = QGridLayout()
        for i,k in enumerate(("crypto","protection","metadata","integrity","formatname")):
            grid.addWidget(w.label(k,"muted"),(i//3)*2,i%3)
            grid.addWidget(self.value(k),1+(i//3)*2,i%3)
            grid.setColumnStretch(i%3,1)
        box.addLayout(grid)
        box = w.card(w.pages[3])
        box.addWidget(w.label("history","caption"))
        self.log = QPlainTextEdit(readOnly=True)
        self.log.setMinimumHeight(145)
        box.addWidget(self.log)
        box.addWidget(w.label("explain","muted"))

    def value(self,k,style=""):
        val = QLabel(objectName=style)
        val.setWordWrap(True)
        self.labels.setdefault(k,[]).append(val)
        return val

    def start(self):
        self.worker.start()
        self.timer.start(40)

    def stop(self):
        self.timer.stop()
        self.worker.requestInterruption()
        self.worker.wait()

    def set_seed(self,seed):
        self.worker.seed = seed

    def animate(self):
        if self.w.stack.currentIndex()==0:
            for r in self.rings:
                r.update()

    def accept(self,data):
        self.data = data
        self.latency = (time.monotonic()-data[-1])*1000
        if not self.history or data[5]!=self.history[-1][5]:
            self.history.append(data)
            self.update_log()
        self.render()

    def update_log(self):
        loc = self.w.lang.locale
        self.log.setPlainText("\n".join(
            loc.toString(QDateTime.fromMSecsSinceEpoch(d),QLocale.ShortFormat)+"    "+
            loc.toString(slot)+"    /    "+loc.toString(n)
            for slot,n,d,*_ in reversed(self.history)))

    def render(self):
        w,t,loc = self.w,self.w.t,self.w.lang.locale
        if not self.data:
            w.light.setText(t("untested"))
            return
        slot,n,d,cpu,mem,up,_ = self.data
        w.light.setText("●  "+t("active"))
        for r,text,fraction in zip(self.rings,[loc.toString(slot),loc.toString(n)],
                                   [(slot%1000)/1000,n/128]):
            r.text,r.target=text,fraction
        def measure(x,unit):
            return "N/A" if x is None else loc.toString(x,"f",1)+" "+unit
        mode = t(["password","windows","portable"][w.mode-1]) if w.mode else t("untested")
        values = dict(round=loc.toString(slot),length=loc.toString(n),interval="10 ms",
            engine=t("active"),updated=loc.toString(QDateTime.fromMSecsSinceEpoch(d).time(),QLocale.LongFormat),
            minimum="32",maximum="128",lockstatus=t("loaded" if self.worker.seed else "session"),
            cpu=measure(cpu,"%"),memory=measure(mem,"MiB"),uptime=loc.toString(up)+" s",
            latency=measure(self.latency,"ms"),crypto=t("available"),protection=mode,
            metadata=t("protected" if w.mode and w.fmt=="DDC3" else "untested"),
            integrity=t(w.auth),formatname=w.fmt)
        for k,items in self.labels.items():
            for obj in items:
                obj.setText(values[k])
