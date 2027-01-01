from dataclasses import dataclass

from fastapi import FastAPI, HTTPException
from pydantic import StrictBool

from calculation import BillError, Friend, Split, split_bill

app = FastAPI(title="Bill splitter")


@dataclass
class StrictFriend(Friend):
    # A plain bool would also accept text such as "yes" or "no".
    sharing: StrictBool


@dataclass
class Bill:
    total: str
    friends: list[StrictFriend]
    payer: str


@app.post("/split")
def split(bill: Bill) -> Split:
    try:
        return split_bill(bill.total, bill.friends, bill.payer)
    except BillError as error:
        raise HTTPException(status_code=400, detail=str(error))
