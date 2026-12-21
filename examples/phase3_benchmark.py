"""Synthetic Phase 3 benchmarks, using temporary storage and local stdio only."""

from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import psutil


def median_ms(fn, count=10):
    times = []
    for _ in range(count):
        start = time.perf_counter()
        fn()
        times.append((time.perf_counter() - start) * 1000)
    return round(statistics.median(times), 3)


def rss_mib():
    proc = psutil.Process()
    total = proc.memory_info().rss
    for child in proc.children(recursive=True):
        try:
            total += child.memory_info().rss
        except psutil.NoSuchProcess:
            pass
    return round(total / 2**20, 2)


def cli_metrics(home):
    env = {
        **os.environ,
        "BALAJI_HOME": home,
        "BALAJI_DB": home + "/cli.sqlite3",
        "BALAJI_OLLAMA_URL": "http://127.0.0.1:1",
    }
    command = [sys.executable, "-m", "balaji", "--help"]
    help_ms = median_ms(lambda: subprocess.run(command, env=env, stdout=subprocess.DEVNULL, check=True), 3)
    script = (
        "from balaji import config, storage; from balaji.terminal import main; "
        'config.save_settings(config.Settings(setup_complete=True)); storage.init_db(); print("READY",flush=True); main()'
    )
    start = time.perf_counter()
    proc = subprocess.Popen(
        [sys.executable, "-u", "-c", script],
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    try:
        assert proc.stdout and proc.stdin
        output = b""
        while not output.endswith(b"You: "):
            byte = proc.stdout.read(1)
            if not byte:
                raise RuntimeError("CLI ended before the prompt")
            output += byte
        startup = round((time.perf_counter() - start) * 1000, 2)
        idle = round(psutil.Process(proc.pid).memory_info().rss / 2**20, 2)
        proc.stdin.write(b"/exit\n")
        proc.stdin.flush()
        proc.wait(timeout=5)
        return {"cli_help_median_ms": help_ms, "terminal_prompt_ms": startup, "terminal_idle_rss_mib": idle}
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def main():
    with tempfile.TemporaryDirectory(prefix="balaji-benchmark-") as home:
        os.environ["BALAJI_HOME"] = home
        os.environ["BALAJI_DB"] = home + "/bench.sqlite3"
        os.environ["BALAJI_OLLAMA_URL"] = "http://127.0.0.1:1"
        result = cli_metrics(home)
        from balaji import storage
        from balaji.inference_types import Cancellation
        from balaji.mcp import client, dispatcher, registry, state
        from balaji.mcp.catalog import BUILTINS
        from balaji.mcp.sdk import inventory, register_native
        from balaji.mcp.types import Outcome

        storage.init_db()
        caller = state.local_caller("benchmark")
        result["available_ram_mib"] = round(psutil.virtual_memory().available / 2**20, 2)
        result["native_discovery_median_ms"] = median_ms(inventory.all, 100)
        result["permission_median_ms"] = median_ms(lambda: dispatcher.policy(BUILTINS["get_current_time"]), 30)
        start = time.perf_counter()
        assert dispatcher.invoke("get_current_time", {}, caller).ok
        result["native_cold_ms"] = round((time.perf_counter() - start) * 1000, 3)
        result["native_time_median_ms"] = median_ms(lambda: dispatcher.invoke("get_current_time", {}, caller), 15)
        result["native_warm_rss_mib"] = rss_mib()
        script = Path(__file__).resolve().with_name("phase3_mcp_server.py")
        options = registry.validated_options(
            "bench", {"kind": "stdio", "command": sys.executable, "args": [str(script)]}
        )
        state.register("bench", options, registry.fingerprint("bench", options))
        start = time.perf_counter()
        discovery = client.discover("bench")
        result["mcp_cold_discovery_ms"] = round((time.perf_counter() - start) * 1000, 3)
        result["mcp_warm_discovery_median_ms"] = median_ms(lambda: client.discover("bench"), 10)
        echo = next(tool for tool in discovery.tools if tool.name == "echo")
        state.set_permission(echo, "ask")

        def run_echo():
            assert dispatcher.invoke(echo.id, {"value": "synthetic"}, caller, approval=lambda *_: True).ok

        run_echo()
        result["mcp_warm_echo_median_ms"] = median_ms(run_echo, 10)
        result["mcp_connected_tree_rss_mib"] = rss_mib()
        children = psutil.Process().children(recursive=True)
        start = time.perf_counter()
        client.close_all()
        result["mcp_disconnect_ms"] = round((time.perf_counter() - start) * 1000, 3)
        result["mcp_children_remaining"] = sum(child.is_running() for child in children)
        result["post_disconnect_rss_mib"] = rss_mib()
        wait_tool = client.resolve("bench__wait", Cancellation())
        state.set_permission(wait_tool, "ask")
        cancel = Cancellation()
        from balaji.mcp import lifecycle

        with ThreadPoolExecutor(max_workers=1) as pool:
            waiting = pool.submit(
                dispatcher.invoke, wait_tool.id, {"seconds": 10.0}, caller, approval=lambda *_: True, cancel=cancel
            )
            deadline = time.monotonic() + 5
            while not any(row["state"] == "executing" for row in lifecycle.history(tool_id=wait_tool.id)):
                if time.monotonic() > deadline:
                    raise RuntimeError("MCP synthetic wait did not start")
                time.sleep(0.005)
            time.sleep(0.15)  # allow the local request to reach the server
            start = time.perf_counter()
            cancel.cancel()
            stopped = waiting.result(timeout=5)
            assert stopped.state == "cancelled"
            result["mcp_cancellation_ms"] = round((time.perf_counter() - start) * 1000, 3)
            result["mcp_connected_after_cancel"] = client.connected("bench")

        entered = Event()

        def slow(args, cancel):
            entered.set()
            while not cancel.cancelled:
                time.sleep(0.005)
            cancel.check()
            return Outcome("success", "Finished")

        tool = register_native(
            namespace="bench-native",
            name="slow",
            description="Synthetic delay",
            version="1",
            input_schema={"type": "object"},
            output_schema={"type": "object"},
            permission="system.read",
            handler=slow,
            timeout=5,
        )
        state.set_permission(tool, "always")
        a, b = Cancellation(), Cancellation()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(dispatcher.invoke, tool.id, {}, caller, cancel=a)
            second = pool.submit(dispatcher.invoke, tool.id, {}, caller, cancel=b)
            assert entered.wait(2)
            samples = []
            for _ in range(5):
                time.sleep(0.02)
                samples.append(rss_mib())
            result["two_concurrent_native_peak_sample_rss_mib"] = max(samples)
            start = time.perf_counter()
            a.cancel()
            b.cancel()
            assert first.result(timeout=2).state == second.result(timeout=2).state == "cancelled"
            result["native_cancellation_ms"] = round((time.perf_counter() - start) * 1000, 3)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
