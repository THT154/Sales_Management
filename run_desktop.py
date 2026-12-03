"""Launch the desktop UI and a local API service in the same application process.

Run this on the computer hosting MySQL.  Other LAN workstations run
``python -m client.main`` and point CLIENT_API_URL at this machine.

Start-up sequence
-----------------
1. Load .env.
2. Start uvicorn in a daemon thread.
3. Poll GET /health every 0.4 s (up to 45 s total) waiting for the server to
   become ready (schema creation + role seeding can take a moment on first run).
4. Once healthy, hand off to the PyQt5 event loop.
5. When Qt exits, signal the server thread to stop and join it.
"""
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

# Prefer this project's virtual environment when the launcher is run with a
# system Python. This avoids starting the API under one interpreter and then
# failing to import desktop dependencies such as qtawesome from another.
_PROJECT_ROOT = Path(__file__).resolve().parent
_VENV_PYTHON = _PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
_REEXEC_GUARD = "SALESHUB_VENV_REEXEC"
if (
    _VENV_PYTHON.is_file()
    and not os.environ.get(_REEXEC_GUARD)
    and Path(sys.executable).resolve() != _VENV_PYTHON.resolve()
):
    print("Đang chuyển sang Python trong .venv của SalesHub...", flush=True)
    environment = os.environ.copy()
    environment[_REEXEC_GUARD] = "1"
    os.execve(str(_VENV_PYTHON), [str(_VENV_PYTHON), *sys.argv], environment)

from dotenv import load_dotenv
import uvicorn

load_dotenv()

# How long to suppress connection-refused / timeout noise while the server
# is still starting up.  After this many seconds we start showing warnings.
_SILENT_WINDOW = 5.0
# Total time to wait for the server before giving up.
_STARTUP_TIMEOUT = 45.0


def _wait_for_server(api_url: str, thread: threading.Thread) -> bool:
    """Poll *api_url/health* until it returns HTTP 200 or the deadline passes.

    Returns True when the server is ready, False on timeout.
    Connection errors during the first ``_SILENT_WINDOW`` seconds are
    suppressed so the console stays clean on a normal cold start.
    """
    deadline = time.monotonic() + _STARTUP_TIMEOUT
    start = time.monotonic()

    while thread.is_alive() and time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(api_url + "/health", timeout=1) as resp:
                if resp.status == 200:
                    return True
        except (OSError, urllib.error.URLError):
            # Silence expected connection-refused / timeout noise while the
            # server is still initialising.  Show a dot after the quiet window
            # so the user knows the process is alive.
            elapsed = time.monotonic() - start
            if elapsed > _SILENT_WINDOW:
                print(".", end="", flush=True)

        time.sleep(0.4)

    return False


def main() -> None:
    # Fail before starting the API if the selected interpreter lacks desktop
    # packages. This turns a late traceback into an actionable setup message.
    import importlib.util

    missing = [
        package for package in ("PyQt5", "qtawesome", "matplotlib")
        if importlib.util.find_spec(package) is None
    ]
    if missing:
        print(
            "Thiếu thư viện giao diện: " + ", ".join(missing) + ".\n"
            "Hãy kích hoạt .venv rồi chạy: python -m pip install -r requirements.txt",
            file=sys.stderr,
        )
        raise SystemExit(1)

    host = os.getenv("SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("SERVER_PORT", "8000"))
    api_url = os.getenv("CLIENT_API_URL", f"http://127.0.0.1:{port}").rstrip("/")

    config = uvicorn.Config(
        "server.main:app",
        host=host,
        port=port,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="sales-api", daemon=True)

    print("Đang khởi động SalesHub...", flush=True)
    thread.start()

    ready = _wait_for_server(api_url, thread)

    if not ready:
        print(
            "\n\nKhông khởi động được API trong "
            f"{_STARTUP_TIMEOUT:.0f} giây.\n"
            "Kiểm tra:\n"
            "  • MySQL đang chạy và cấu hình DATABASE_URL trong .env đúng\n"
            "  • Cổng SERVER_PORT không bị chiếm\n"
            "  • Xem thông báo lỗi phía trên",
            file=sys.stderr,
        )
        server.should_exit = True
        thread.join(timeout=3)
        raise SystemExit(1)

    print(" Sẵn sàng.", flush=True)

    # Import lazily so PyQt5 is not loaded until the server is confirmed ready.
    from client.main import main as desktop_main
    desktop_main()

    # Qt event loop has exited — shut down the background API server.
    server.should_exit = True
    thread.join(timeout=5)


if __name__ == "__main__":
    main()
