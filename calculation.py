import re
from dataclasses import dataclass
from decimal import Decimal

LARGEST_TOTAL = Decimal("999999999.99")


class BillError(Exception):
    """The bill breaks a rule. The message is written for the person using the app."""


@dataclass
class Friend:
    name: str
    sharing: bool


@dataclass
class Amount:
    name: str
    amount: str


@dataclass
class Split:
    payer: str
    shares: list[Amount]
    debts: list[Amount]


def split_bill(total: str, friends: list[Friend], payer: str) -> Split:
    """Split the total equally between the friends who are sharing."""
    total_paise = _read_total(total)
    names = _read_names(friends)
    sharers = [name for name, friend in zip(names, friends) if friend.sharing]
    if not sharers:
        raise BillError("Add at least one friend and tick who is sharing the bill.")
    payer = _find_payer(payer, names)
    each, leftover = divmod(total_paise, len(sharers))

    shares = []
    debts = []
    for position, name in enumerate(sharers):
        # The first sharers in the list take one leftover paisa each.
        paise = each + 1 if position < leftover else each
        share = Amount(name, _as_text(paise))
        shares.append(share)
        if name != payer and paise > 0:
            debts.append(share)
    return Split(payer, shares, debts)


def _read_total(total: str) -> int:
    """Return the total in whole paise."""
    # [0-9] and not \d, which also matches digits from other scripts.
    number = re.fullmatch(r"-?[0-9]+(?:\.([0-9]+))?", total.strip())
    if not number:
        raise BillError("Enter the total as a plain number, such as 1200.50.")
    if len(number[1] or "") > 2:
        raise BillError("The total can have at most 2 decimals.")
    amount = Decimal(number[0])
    if amount <= 0:
        raise BillError("The total must be more than zero.")
    # Checked before int(), which can't take a very long run of digits.
    if amount > LARGEST_TOTAL:
        raise BillError("The total is too large.")
    return int(amount * 100)


def _read_names(friends: list[Friend]) -> list[str]:
    """Return every friend's tidied name, in list order."""
    names = [_tidy(friend.name) for friend in friends]
    for number, name in enumerate(names, start=1):
        if not name:
            raise BillError(f"Friend {number} has no name.")

    first_spelling = {}
    for name in names:
        key = name.casefold()
        if key in first_spelling:
            raise BillError(
                f"{first_spelling[key]} is in the list more than once. "
                "Remove one or use a different name."
            )
        first_spelling[key] = name
    return names


def _find_payer(payer: str, names: list[str]) -> str:
    """Return the payer's name as it is spelled in the list."""
    wanted = _tidy(payer).casefold()
    for name in names:
        if name.casefold() == wanted:
            return name
    raise BillError("Choose who paid from the list of friends.")


def _tidy(name: str) -> str:
    """Trim the ends and turn several spaces in a row into one."""
    return " ".join(name.split())


def _as_text(paise: int) -> str:
    return f"{paise // 100}.{paise % 100:02d}"
