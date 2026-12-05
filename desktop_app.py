"""Native Desktop launcher for Creator Studio Agent (macOS, Windows, Linux)."""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_server(url: str, timeout: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout
    health_url = f"{url}/_stcore/health"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=1.5) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.25)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch Creator Studio Agent as a desktop application.")
    parser.add_argument("--browser", action="store_true", help="Open in default browser instead of native window.")
    parser.add_argument("--mobile-preview", action="store_true", help="Open native window sized like a phone.")
    args = parser.parse_args()

    port = _find_free_port()
    url = f"http://127.0.0.1:{port}"
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(BASE_DIR / "app.py"),
        "--server.port",
        str(port),
        "--server.address",
        "127.0.0.1",
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
    ]
    env = {**os.environ, "STREAMLIT_SERVER_HEADLESS": "true"}
    proc = subprocess.Popen(cmd, cwd=str(BASE_DIR), env=env)

    try:
        if not _wait_for_server(url):
            print("Timed out waiting for Creator Studio Agent server to start.", file=sys.stderr)
            return 1

        if not args.browser:
            try:
                import webview

                width, height = (412, 892) if args.mobile_preview else (1280, 860)
                webview.create_window(
                    "Creator Studio Agent",
                    url,
                    width=width,
                    height=height,
                    min_size=(380, 640),
                    background_color="#FFFFFF",
                )
                webview.start()
                return 0
            except ImportError:
                print("pywebview not installed; opening in browser. Install requirements-desktop.txt for a native window.")

        webbrowser.open(url)
        print(f"Creator Studio Agent running at {url}. Press Ctrl+C to stop.")
        proc.wait()
        return proc.returncode or 0
    except KeyboardInterrupt:
        return 0
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
