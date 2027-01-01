# Bill splitter

A small app that splits one bill equally between friends and shows who owes the payer how much. It runs on your own computer, in your browser.

## What you need

[uv](https://docs.astral.sh/uv/getting-started/installation/). It gets the right Python version and packages by itself, so the first start needs an internet connection and takes a little longer.

## Start and stop

In a terminal, in this folder:

```
uv run start.py
```

Your browser opens the app. If it doesn't, go to http://127.0.0.1:8501.

To stop the app, press Ctrl+C in the terminal.

If it says a port is busy, the app is probably already open in another window.

## Split a bill

1. Type the total, with tax and tip already included. Use a plain number such as 1200.50, without commas or ₹.
2. Add each friend's name.
3. Untick anyone who isn't sharing the bill.
4. Pick who paid. This can be someone who isn't sharing.
5. Press Split.

₹100 between three people can't be split evenly, so the first person in the list pays the extra paisa: 33.34, 33.33 and 33.33.

Nothing is saved. Refreshing the page or pressing Start over clears the bill.

## Run the tests

```
uv run pytest
```

## How it is built

| File | What it does |
|---|---|
| `calculation.py` | Checks the bill and works out the shares |
| `api.py` | The backend (FastAPI), which passes bills to the calculation |
| `screen.py` | The page you see (Streamlit) |
| `start.py` | Starts and stops the backend and the page together |
