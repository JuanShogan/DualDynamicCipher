import os
import time
from PySide6.QtCore import QThread, Signal
import pair
from .system_monitor import SystemMonitor


class Sampler(QThread):
    sample = Signal(object)

    def __init__(self):
        super().__init__()
        self.seed = None

    def run(self):
        initial = os.urandom(32)
        start = last = time.monotonic()
        monitor = SystemMonitor()
        use = mem = None
        while not self.isInterruptionRequested():
            now = time.monotonic()
            if now - last >= 1:
                use, mem = monitor.sample(now - last)
                last = now
            t = time.time_ns()
            slot, lock, _ = pair.dynamic(self.seed or initial, t)
            self.sample.emit(
                (slot, len(lock), t // 1000000, use, mem, int(now - start), now)
            )
            self.msleep(50)
