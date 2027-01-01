from pathlib import Path

import httpx2
import pytest
from streamlit.testing.v1 import AppTest

SCREEN = Path(__file__).parent.parent / "screen.py"


class PretendBackend:
    """Stands in for httpx2.post: keeps what was sent and gives the chosen reply."""

    def __init__(self):
        self.sent = None
        self.reply = None

    def post(self, url, *, json, timeout):
        self.sent = (url, json)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.fixture
def backend(monkeypatch):
    pretend = PretendBackend()
    monkeypatch.setattr(httpx2, "post", pretend.post)
    return pretend


def find(widgets, label):
    return next(widget for widget in widgets if widget.label == label)


def open_screen(*names):
    """Open the page and add these friends."""
    screen = AppTest.from_file(SCREEN).run()
    for name in names:
        find(screen.text_input, "Friend's name").input(name)
        find(screen.button, "Add").click().run()
    return screen


def press(screen, label):
    find(screen.button, label).click().run()
    assert not screen.exception


def test_split_sends_the_bill_and_shows_who_owes_the_payer(backend):
    backend.reply = httpx2.Response(
        200,
        json={
            "payer": "Ravi",
            "shares": [
                {"name": "Asha", "amount": "33.34"},
                {"name": "Ravi", "amount": "33.33"},
                {"name": "Meera", "amount": "33.33"},
            ],
            "debts": [
                {"name": "Asha", "amount": "33.34"},
                {"name": "Meera", "amount": "33.33"},
            ],
        },
    )
    screen = open_screen("Asha", "Ravi", "Meera", "Kabir")
    find(screen.text_input, "Bill total (₹)").input("100.00")
    find(screen.checkbox, "Kabir").uncheck()
    find(screen.selectbox, "Who paid?").select("Ravi")
    press(screen, "Split")

    assert backend.sent == (
        "http://127.0.0.1:8000/split",
        {
            "total": "100.00",
            "friends": [
                {"name": "Asha", "sharing": True},
                {"name": "Ravi", "sharing": True},
                {"name": "Meera", "sharing": True},
                {"name": "Kabir", "sharing": False},
            ],
            "payer": "Ravi",
        },
    )
    assert [line.value for line in screen.text] == [
        "Asha: ₹33.34",
        "Ravi: ₹33.33",
        "Meera: ₹33.33",
        "Asha owes Ravi ₹33.34",
        "Meera owes Ravi ₹33.33",
    ]


def errors(screen):
    """The messages as the browser shows them, without the \\ that keep symbols plain."""
    return [error.value.replace("\\", "") for error in screen.error]


def test_message_from_the_backend_is_shown(backend):
    message = "Ravi is in the list more than once. Remove one or use a different name."
    backend.reply = httpx2.Response(400, json={"detail": message})
    screen = open_screen("Ravi", "ravi")
    press(screen, "Split")

    assert errors(screen) == [message]


@pytest.mark.parametrize(
    "problem", [httpx2.ConnectError("refused"), httpx2.ReadTimeout("too slow")]
)
def test_backend_not_answering_is_explained(backend, problem):
    backend.reply = problem
    screen = open_screen("Ravi")
    press(screen, "Split")

    assert errors(screen) == [
        "Can't reach the backend. Start the app again with: uv run start.py"
    ]


@pytest.mark.parametrize("status", [422, 500])
def test_any_other_reply_shows_a_general_message(backend, status):
    backend.reply = httpx2.Response(status, text="Internal Server Error")
    screen = open_screen("Ravi")
    press(screen, "Split")

    assert errors(screen) == [
        "Something went wrong. Look at the terminal window for details."
    ]


def test_split_with_no_debts_says_nobody_owes_anything(backend):
    shares = [{"name": "Ravi", "amount": "50.00"}]
    backend.reply = httpx2.Response(
        200, json={"payer": "Ravi", "shares": shares, "debts": []}
    )
    screen = open_screen("Ravi")
    press(screen, "Split")

    assert [line.value for line in screen.text] == [
        "Ravi: ₹50.00",
        "Nobody owes anything.",
    ]


@pytest.mark.parametrize("name", ["", "   "])
def test_adding_an_empty_name_asks_for_one(name):
    screen = open_screen("Ravi", name)

    assert [warning.value for warning in screen.warning] == ["Type a name first."]
    assert [tick.label for tick in screen.checkbox] == ["Ravi"]


def ticks(screen):
    return [(tick.label, tick.value) for tick in screen.checkbox]


def remove_friend(screen, position):
    buttons = [button for button in screen.button if button.label == "Remove"]
    buttons[position].click().run()
    assert not screen.exception


@pytest.mark.parametrize(
    ("position", "left"),
    [
        (0, [("Meera", False), ("Ravi", True), ("Asha", True)]),
        (2, [("Ravi", False), ("Meera", False), ("Asha", True)]),
    ],
)
def test_remove_takes_out_the_right_one_of_two_same_names(position, left):
    screen = open_screen("Ravi", "Meera", "Ravi", "Asha")
    screen.checkbox[0].uncheck()
    screen.checkbox[1].uncheck().run()
    remove_friend(screen, position)

    assert ticks(screen) == left


def test_removing_the_payer_leaves_nobody_picked():
    screen = open_screen("Asha", "Ravi", "Meera")
    find(screen.selectbox, "Who paid?").select("Ravi").run()
    remove_friend(screen, 1)

    assert find(screen.selectbox, "Who paid?").value is None


def test_removing_someone_else_keeps_the_payer():
    screen = open_screen("Asha", "Ravi", "Meera")
    find(screen.selectbox, "Who paid?").select("Ravi").run()
    remove_friend(screen, 0)

    assert find(screen.selectbox, "Who paid?").value == "Ravi"


def test_removing_the_payer_never_moves_the_pick_to_a_friend_with_the_same_name():
    screen = open_screen("Ravi", "Asha", "Ravi")
    find(screen.selectbox, "Who paid?").select("Ravi").run()
    remove_friend(screen, 2)

    assert find(screen.selectbox, "Who paid?").value is None
