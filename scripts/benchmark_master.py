"""Reproducible synthetic/offscreen performance measurements; no microphone use."""

from __future__ import annotations

import json
import os
import statistics
import sys
import tempfile
import time
from threading import Thread

import psutil


def stats(samples: list[float]) -> dict:
    ordered = sorted(samples)
    return {
        "median_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))], 3),
    }


def main():
    with tempfile.TemporaryDirectory(prefix="balaji-master-bench-") as home:
        os.environ.update(
            BALAJI_HOME=home,
            BALAJI_DB=home + "/benchmark.sqlite3",
            BALAJI_OLLAMA_URL="http://127.0.0.1:1",
            QT_QPA_PLATFORM="offscreen",
        )
        from balaji import storage, voice
        from balaji.capabilities import load
        from balaji.inference_types import Cancellation, Cancelled
        from balaji.mcp import dispatcher, state

        storage.init_db()
        initial = psutil.Process().memory_info().rss / 2**20
        load()
        caller = state.local_caller("benchmark")
        assert dispatcher.invoke("get_current_time", {}, caller).ok
        times = []
        for _ in range(25):
            start = time.perf_counter()
            assert dispatcher.invoke("get_current_time", {}, caller).ok
            times.append((time.perf_counter() - start) * 1000)
        report = {
            "physical_ram_mib": round(psutil.virtual_memory().total / 2**20, 2),
            "available_ram_mib": round(psutil.virtual_memory().available / 2**20, 2),
            "core_initial_rss_mib": round(initial, 2),
            "core_warm_rss_mib": round(psutil.Process().memory_info().rss / 2**20, 2),
            "deterministic": stats(times),
        }
        token = Cancellation()
        cancelled = []

        def wait():
            try:
                voice.execute(
                    [sys.executable, "-c", "import time; time.sleep(30)"], label="Synthetic wait", cancel=token
                )
            except Cancelled:
                cancelled.append(True)

        worker = Thread(target=wait)
        worker.start()
        time.sleep(0.1)
        start = time.perf_counter()
        token.cancel()
        worker.join(2)
        assert cancelled and not worker.is_alive()
        report["synthetic_speech_process_cancel_ms"] = round((time.perf_counter() - start) * 1000, 3)
        try:
            from PySide6.QtWidgets import QApplication

            from balaji.desktop import Orb
            from balaji.voice_session import VoiceState
        except ImportError:
            report["orb"] = "Optional desktop dependency unavailable"
        else:
            app = QApplication.instance() or QApplication(["benchmark"])
            orb = Orb()
            activation = []
            for _ in range(25):
                start = time.perf_counter()
                orb.set_state(VoiceState.LISTENING)
                app.processEvents()
                assert orb.isVisible()
                activation.append((time.perf_counter() - start) * 1000)
                orb.set_state(VoiceState.IDLE)
                app.processEvents()
            report["offscreen_orb_activation"] = stats(activation)
            report["core_plus_offscreen_qt_rss_mib"] = round(psutil.Process().memory_info().rss / 2**20, 2)
            ticks = []
            orb.timer.timeout.connect(lambda: ticks.append(time.perf_counter()))
            orb.set_state(VoiceState.LISTENING)
            start = time.perf_counter()
            while time.perf_counter() - start < 1:
                app.processEvents()
                time.sleep(0.003)
            orb.set_state(VoiceState.IDLE)
            report["offscreen_animation_ticks_per_second"] = len(ticks)
            orb.close()
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
