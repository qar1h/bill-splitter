from decimal import Decimal

import pytest

from calculation import Amount, BillError, Friend, Split, split_bill


def test_leftover_paisa_goes_to_the_first_sharer():
    friends = [Friend("Asha", True), Friend("Ravi", True), Friend("Meera", True)]

    assert split_bill("100.00", friends, payer="Ravi") == Split(
        payer="Ravi",
        shares=[
            Amount("Asha", "33.34"),
            Amount("Ravi", "33.33"),
            Amount("Meera", "33.33"),
        ],
        debts=[Amount("Asha", "33.34"), Amount("Meera", "33.33")],
    )


def test_friend_who_is_not_sharing_has_no_share_and_owes_nothing():
    friends = [Friend("Kabir", False), Friend("Asha", True), Friend("Ravi", True)]

    assert split_bill("500.00", friends, payer="Ravi") == Split(
        payer="Ravi",
        shares=[Amount("Asha", "250.00"), Amount("Ravi", "250.00")],
        debts=[Amount("Asha", "250.00")],
    )


def test_everyone_sharing_owes_a_payer_who_is_not_sharing():
    friends = [Friend("Asha", True), Friend("Ravi", False), Friend("Meera", True)]

    assert split_bill("100.00", friends, payer="Ravi") == Split(
        payer="Ravi",
        shares=[Amount("Asha", "50.00"), Amount("Meera", "50.00")],
        debts=[Amount("Asha", "50.00"), Amount("Meera", "50.00")],
    )


def test_nobody_is_listed_as_owing_nothing():
    friends = [Friend("Asha", True), Friend("Ravi", True), Friend("Meera", True)]

    assert split_bill("0.01", friends, payer="Asha") == Split(
        payer="Asha",
        shares=[Amount("Asha", "0.01"), Amount("Ravi", "0.00"), Amount("Meera", "0.00")],
        debts=[],
    )


@pytest.mark.parametrize(
    ("total", "each"),
    [("100", "50.00"), ("100.5", "50.25"), ("100.50", "50.25")],
)
def test_total_can_have_no_decimals_one_or_two(total, each):
    friends = [Friend("Asha", True), Friend("Ravi", True)]

    result = split_bill(total, friends, payer="Ravi")

    assert result.shares == [Amount("Asha", each), Amount("Ravi", each)]


@pytest.mark.parametrize("group_size", [1, 2, 3, 4, 6, 7, 11, 30])
@pytest.mark.parametrize(
    "total",
    ["0.01", "0.05", "0.29", "1.00", "19.99", "100.00", "1234.56", "999999999.99"],
)
def test_shares_add_up_to_the_total_and_differ_by_one_paisa_at_most(total, group_size):
    friends = [Friend(f"Friend {number}", True) for number in range(group_size)]

    result = split_bill(total, friends, payer="Friend 0")

    amounts = [Decimal(share.amount) for share in result.shares]
    assert len(amounts) == group_size
    assert sum(amounts) == Decimal(total)
    assert max(amounts) - min(amounts) <= Decimal("0.01")


def refusal(total="100", friends=(("Asha", True), ("Ravi", True)), payer="Ravi"):
    """Split a bill that should be refused, and return the message."""
    with pytest.raises(BillError) as error:
        split_bill(total, [Friend(name, sharing) for name, sharing in friends], payer)
    return str(error.value)


@pytest.mark.parametrize(
    "total",
    ["", "   ", "abc", "1,200", "₹100", "1 200", "1e5", "NaN", "Infinity"]
    + ["+5", ".5", "5.", "1.2.3", "--5", "1_000", "१२", "１２", "−5"],
)
def test_total_that_is_not_a_plain_number_is_refused(total):
    assert refusal(total) == "Enter the total as a plain number, such as 1200.50."


@pytest.mark.parametrize("total", ["1.234", "100.000", "0.001"])
def test_total_with_more_than_two_decimals_is_refused(total):
    assert refusal(total) == "The total can have at most 2 decimals."


@pytest.mark.parametrize("total", ["0", "0.00", "-0", "-5", "-0.01"])
def test_total_of_zero_or_less_is_refused(total):
    assert refusal(total) == "The total must be more than zero."


@pytest.mark.parametrize(
    "total",
    ["1000000000", "1000000000.00", pytest.param("9" * 5000, id="5000 digits")],
)
def test_total_above_the_limit_is_refused(total):
    assert refusal(total) == "The total is too large."


@pytest.mark.parametrize("blank", ["", "   ", "\t"])
def test_friend_without_a_name_is_refused(blank):
    friends = [("Asha", True), (blank, True), ("Ravi", True)]

    assert refusal(friends=friends) == "Friend 2 has no name."


def test_friend_without_a_name_is_counted_with_the_unticked_friends():
    friends = [("Asha", False), ("Ravi", True), ("", False)]

    assert refusal(friends=friends) == "Friend 3 has no name."


@pytest.mark.parametrize(
    ("first", "second", "shown"),
    [
        ("Ravi", "Ravi", "Ravi"),
        ("Ravi", " ravi ", "Ravi"),
        ("Ravi", "RAVI", "Ravi"),
        ("Asha Rao", "asha  rao", "Asha Rao"),
        ("  Asha   Rao ", "asha rao", "Asha Rao"),
        ("Strauß", "STRAUSS", "Strauß"),
    ],
)
def test_repeated_name_is_refused(first, second, shown):
    friends = [(first, True), ("Meera", True), (second, False)]

    assert refusal(friends=friends, payer="Meera") == (
        f"{shown} is in the list more than once. Remove one or use a different name."
    )


def test_names_are_returned_without_extra_spaces():
    friends = [Friend("  Asha   Rao ", True), Friend("Ravi", True), Friend("Ravi K", True)]

    assert split_bill("3.00", friends, payer="Ravi") == Split(
        payer="Ravi",
        shares=[Amount("Asha Rao", "1.00"), Amount("Ravi", "1.00"), Amount("Ravi K", "1.00")],
        debts=[Amount("Asha Rao", "1.00"), Amount("Ravi K", "1.00")],
    )


@pytest.mark.parametrize("friends", [[], [("Asha", False), ("Ravi", False)]])
def test_bill_with_nobody_sharing_is_refused(friends):
    assert refusal(friends=friends) == (
        "Add at least one friend and tick who is sharing the bill."
    )


@pytest.mark.parametrize("payer", ["", "  ", "Kabir", "Rav"])
def test_payer_who_is_not_in_the_list_is_refused(payer):
    assert refusal(payer=payer) == "Choose who paid from the list of friends."


@pytest.mark.parametrize("typed", ["ASHA RAO", " asha   rao "])
def test_payer_is_matched_and_spelled_like_the_friend_in_the_list(typed):
    friends = [Friend("Asha Rao", True), Friend("Ravi", True)]

    assert split_bill("100", friends, payer=typed) == Split(
        payer="Asha Rao",
        shares=[Amount("Asha Rao", "50.00"), Amount("Ravi", "50.00")],
        debts=[Amount("Ravi", "50.00")],
    )


@pytest.mark.parametrize("total", ["100", " 100 ", "100\n", "0100.00"])
def test_total_with_spaces_or_leading_zeros_is_read(total):
    result = split_bill(total, [Friend("Ravi", True)], payer="Ravi")

    assert result.shares == [Amount("Ravi", "100.00")]


@pytest.mark.parametrize(
    ("bill", "message"),
    [
        pytest.param(
            {"total": "-1.234"},
            "The total can have at most 2 decimals.",
            id="decimals before more than zero",
        ),
        pytest.param(
            {"total": "1000000000.123"},
            "The total can have at most 2 decimals.",
            id="decimals before too large",
        ),
        pytest.param(
            {"total": "1000000000", "friends": [("", True)]},
            "The total is too large.",
            id="total before names",
        ),
        pytest.param(
            {"friends": [("Ravi", True), ("ravi", True), ("", True)]},
            "Friend 3 has no name.",
            id="blank name before repeated name",
        ),
        pytest.param(
            {"friends": [("Ravi", False), ("ravi", False)]},
            "Ravi is in the list more than once. Remove one or use a different name.",
            id="repeated name before nobody sharing",
        ),
        pytest.param(
            {"friends": [("Ravi", False)], "payer": ""},
            "Add at least one friend and tick who is sharing the bill.",
            id="nobody sharing before payer",
        ),
    ],
)
def test_first_broken_rule_is_the_one_reported(bill, message):
    assert refusal(**bill) == message
