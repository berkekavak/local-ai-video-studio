"""Measure what a job really costs: wall time, peak VRAM, peak RAM.

Every recipe runs inside ``Measure``. The numbers are printed and appended to
``output/measurements.jsonl``, so the tables in the README can be checked and
redone on any machine.

VRAM is read from ``nvidia-smi`` and is the total in use on the first GPU,
including the desktop and other programs; ``vram_before_mb`` is the baseline
right before the job. RAM is system-wide.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import time
from datetime import datetime

from config import OUTPUT_DIR


def _vram_used_mb() -> int | None:
    if not shutil.which("nvidia-smi"):
        return None
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used",
                              "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout
        return int(out.strip().splitlines()[0])
    except (ValueError, IndexError, OSError, subprocess.SubprocessError):
        return None


def _ram_used_gb() -> float | None:
    try:
        import psutil
    except ImportError:
        return None
    return psutil.virtual_memory().used / 1024**3


class Measure:
    """Context manager: ``with Measure("recipe", width=704, ...) as m: ...``"""

    def __init__(self, recipe: str, **params):
        self.recipe, self.params = recipe, params
        self.result: dict = {}
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self.peak_vram = self.vram_before = _vram_used_mb()
        self.peak_ram = self.ram_before = _ram_used_gb()

    def _poll(self) -> None:
        while not self._stop.wait(2.0):
            v, r = _vram_used_mb(), _ram_used_gb()
            if v is not None:
                self.peak_vram = max(self.peak_vram or 0, v)
            if r is not None:
                self.peak_ram = max(self.peak_ram or 0.0, r)

    def __enter__(self) -> "Measure":
        self._t0 = time.time()
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._stop.set()
        self._thread.join(timeout=5)
        if exc_type is not None:
            return
        seconds = time.time() - self._t0
        self.result = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "recipe": self.recipe,
            **self.params,
            "seconds": round(seconds, 1),
            "vram_before_mb": self.vram_before,
            "peak_vram_mb": self.peak_vram,
            "ram_before_gb": round(self.ram_before, 1) if self.ram_before is not None else None,
            "peak_ram_gb": round(self.peak_ram, 1) if self.peak_ram is not None else None,
        }
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        with open(OUTPUT_DIR / "measurements.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(self.result) + "\n")
        took = f"{seconds / 60:.1f} min" if seconds >= 90 else f"{seconds:.0f} s"
        vram = f", peak VRAM {self.peak_vram} MiB" if self.peak_vram is not None else ""
        ram = f", peak RAM {self.peak_ram:.1f} GB" if self.peak_ram is not None else ""
        print(f"  [measure] {self.recipe}: {took}{vram}{ram}")
