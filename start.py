import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ADDRESS = "127.0.0.1"
# Also written in screen.py (backend) and .streamlit/config.toml (screen).
BACKEND_PORT = 8000
SCREEN_PORT = 8501


def main() -> int:
    """Run the backend and the screen until Ctrl+C. Return the exit code."""
    for port in (BACKEND_PORT, SCREEN_PORT):
        if is_busy(port):
            print(
                f"Port {port} is busy, so the app can't start. "
                "It may already be open in another window."
            )
            return 1

    print(f"Bill splitter: http://{ADDRESS}:{SCREEN_PORT}", flush=True)
    print("Press Ctrl+C in this window to stop it.", flush=True)
    programs = []
    try:
        backend = run(
            "uvicorn", "api:app", "--host", ADDRESS, "--port", str(BACKEND_PORT)
        )
        programs.append(backend)
        screen = run("streamlit", "run", "screen.py")
        programs.append(screen)
        wait_for_screen_to_stop(backend, screen)
    except KeyboardInterrupt:
        # Ctrl+C has reached the other two as well, so they are already stopping.
        stop(programs)
        print("Stopped.")
        return 0

    backend.terminate()
    stop(programs)
    print("The screen stopped by itself, so the whole app was stopped.")
    return 1


def is_busy(port: int) -> bool:
    try:
        socket.create_server((ADDRESS, port)).close()
    except OSError:
        return True
    return False


def run(*command: str) -> subprocess.Popen:
    """Start a Python program from the project folder, in this terminal window."""
    return subprocess.Popen([sys.executable, "-m", *command], cwd=PROJECT)


def wait_for_screen_to_stop(
    backend: subprocess.Popen, screen: subprocess.Popen
) -> None:
    """If only the backend stops, say so once and keep waiting.

    The screen stays open so that it can show its own message about the backend.
    """
    backend_running = True
    while screen.poll() is None:
        if backend_running and backend.poll() is not None:
            backend_running = False
            print(
                "The backend stopped by itself. "
                "Press Ctrl+C, then start the app again.",
                flush=True,
            )
        time.sleep(0.2)


def stop(programs) -> None:
    """Give each program 5 seconds to finish, then force it."""
    # A second, impatient Ctrl+C must not interrupt this and leave one running.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    for program in programs:
        try:
            program.wait(timeout=5)
        except subprocess.TimeoutExpired:
            program.kill()
            program.wait()


if __name__ == "__main__":
    sys.exit(main())
