import pytest
from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def bill(**changes):
    """The example bill from the design, with any changes a test needs."""
    return {
        "total": "100.00",
        "friends": [
            {"name": "Asha", "sharing": True},
            {"name": "Ravi", "sharing": True},
            {"name": "Meera", "sharing": True},
            {"name": "Kabir", "sharing": False},
        ],
        "payer": "Ravi",
    } | changes


def test_good_bill_returns_the_shares_and_debts():
    response = client.post("/split", json=bill())

    assert response.status_code == 200
    assert response.json() == {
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
    }


def test_refused_bill_returns_its_message():
    response = client.post("/split", json=bill(total="0"))

    assert response.status_code == 400
    assert response.json() == {"detail": "The total must be more than zero."}


def without_payer():
    sent = bill()
    del sent["payer"]
    return sent


@pytest.mark.parametrize(
    ("sent", "wrong_part"),
    [
        pytest.param(bill(total=100), ["body", "total"], id="total as a number"),
        pytest.param(without_payer(), ["body", "payer"], id="no payer field"),
        pytest.param(
            bill(friends=[{"name": "Ravi", "sharing": "yes"}]),
            ["body", "friends", 0, "sharing"],
            id="sharing as text",
        ),
    ],
)
def test_request_with_the_wrong_shape_is_refused(sent, wrong_part):
    response = client.post("/split", json=sent)

    assert response.status_code == 422
    assert [problem["loc"] for problem in response.json()["detail"]] == [wrong_part]


def test_empty_body_is_refused():
    response = client.post("/split")

    assert response.status_code == 422
    assert [problem["loc"] for problem in response.json()["detail"]] == [["body"]]
