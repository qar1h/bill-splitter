import socket

import pytest

import start


@pytest.fixture
def busy_port():
    with socket.create_server(("127.0.0.1", 0)) as other_program:
        yield other_program.getsockname()[1]


@pytest.fixture
def free_port():
    with socket.create_server(("127.0.0.1", 0)) as other_program:
        port = other_program.getsockname()[1]
    return port


@pytest.mark.parametrize("busy", ["backend", "screen"])
def test_busy_port_is_named_and_nothing_is_started(
    busy, busy_port, free_port, monkeypatch, capsys
):
    def refuse_to_start(*args, **kwargs):
        pytest.fail("a program was started")

    monkeypatch.setattr(start.subprocess, "Popen", refuse_to_start)
    monkeypatch.setattr(start, "BACKEND_PORT", free_port)
    monkeypatch.setattr(start, "SCREEN_PORT", free_port)
    monkeypatch.setattr(start, f"{busy.upper()}_PORT", busy_port)

    assert start.main() == 1
    assert capsys.readouterr().out == (
        f"Port {busy_port} is busy, so the app can't start. "
        "It may already be open in another window.\n"
    )


class PretendProgram:
    def __init__(self):
        self.running = True
        self.ended_by_start = False

    def poll(self):
        return None if self.running else 1

    def wait(self, timeout=None):
        self.running = False

    def terminate(self):
        self.ended_by_start = self.running
        self.running = False


@pytest.fixture
def pretend_app(free_port, monkeypatch):
    """Run start.main() with two pretend programs, and no real waiting."""
    backend, screen = PretendProgram(), PretendProgram()

    def start_program(command, **kwargs):
        return backend if "uvicorn" in command else screen

    def run_main(*events):
        """Each event happens during one wait between two looks at the programs."""
        coming = iter(events)
        monkeypatch.setattr(start.time, "sleep", lambda seconds: next(coming)())
        return start.main()

    monkeypatch.setattr(start, "BACKEND_PORT", free_port)
    monkeypatch.setattr(start, "SCREEN_PORT", free_port)
    monkeypatch.setattr(start.subprocess, "Popen", start_program)
    # main() switches Ctrl+C off at the end, which must not reach the test run.
    monkeypatch.setattr(start.signal, "signal", lambda *args: None)
    return backend, screen, run_main


def nothing():
    pass


def ctrl_c():
    raise KeyboardInterrupt


BACKEND_STOPPED = (
    "The backend stopped by itself. Press Ctrl+C, then start the app again."
)
SCREEN_STOPPED = "The screen stopped by itself, so the whole app was stopped."


def test_screen_stays_open_when_the_backend_stops(pretend_app, capsys):
    backend, screen, run_main = pretend_app
    screen_was_running = []

    def backend_stops():
        backend.running = False

    def look_at_the_screen():
        screen_was_running.append(screen.running)

    exit_code = run_main(
        nothing, backend_stops, look_at_the_screen, look_at_the_screen, ctrl_c
    )

    assert screen_was_running == [True, True]
    assert exit_code == 0
    assert not screen.running
    printed = capsys.readouterr().out.splitlines()
    assert printed[2:] == [BACKEND_STOPPED, "Stopped."]


@pytest.mark.parametrize("backend_stops_first", [False, True])
def test_everything_stops_when_the_screen_stops(
    backend_stops_first, pretend_app, capsys
):
    backend, screen, run_main = pretend_app

    def backend_stops():
        backend.running = not backend_stops_first

    def screen_stops():
        screen.running = False

    assert run_main(backend_stops, nothing, screen_stops) == 1
    assert not backend.running
    assert backend.ended_by_start is not backend_stops_first
    printed = capsys.readouterr().out.splitlines()
    assert printed[2:] == [BACKEND_STOPPED] * backend_stops_first + [SCREEN_STOPPED]
