import os
import time
import win32api
import win32process


class SystemMonitor:
    def __init__(self) -> None:
        self.cpu = time.process_time()

    def sample(self, elapsed: float) -> tuple[float | None, float | None]:
        try:
            now = time.process_time()
            cpu = (now - self.cpu) * 100 / elapsed / (os.cpu_count() or 1)
            self.cpu = now
            mem = (
                win32process.GetProcessMemoryInfo(win32api.GetCurrentProcess())[
                    "WorkingSetSize"
                ]
                / 1048576
            )
            return cpu, mem
        except Exception:
            return None, None
