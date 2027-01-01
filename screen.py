import re

import httpx2
import streamlit as st

BACKEND = "http://127.0.0.1:8000/split"

state = st.session_state


def new_number():
    state.last_number += 1
    return state.last_number


def start_over():
    state.friends = []
    # The bill's number is part of its boxes' keys, so a new bill gets empty boxes.
    state.bill = new_number()


def remove(friend):
    state.friends.remove(friend)
    if state[f"payer-{state.bill}"] == friend["name"]:
        state[f"payer-{state.bill}"] = None


def as_typed(text):
    """Stop Streamlit from reading symbols such as * as formatting."""
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", text)


if "friends" not in state:
    state.last_number = 0
    start_over()

st.set_page_config(page_title="Bill splitter")
st.title("Bill splitter")

total = st.text_input("Bill total (₹)", key=f"total-{state.bill}")

with st.form(f"add-{state.bill}", clear_on_submit=True):
    name = st.text_input("Friend's name")
    add_pressed = st.form_submit_button("Add")
if add_pressed and name.strip():
    # The number tells apart two friends with the same name.
    state.friends.append({"number": new_number(), "name": name})

friends = []
for friend in state.friends:
    tick, button = st.columns([4, 1], vertical_alignment="center")
    number = friend["number"]
    sharing = tick.checkbox(as_typed(friend["name"]), value=True, key=f"sharing-{number}")
    button.button("Remove", key=f"remove-{number}", on_click=remove, args=[friend])
    friends.append({"name": friend["name"], "sharing": sharing})

payer = st.selectbox(
    "Who paid?",
    [friend["name"] for friend in friends],
    index=None,
    placeholder="Choose who paid",
    key=f"payer-{state.bill}",
)

with st.container(horizontal=True):
    split_pressed = st.button("Split", type="primary")
    st.button("Start over", on_click=start_over)

# Messages and the answer come last, so that one disappearing never moves a button.
if add_pressed and not name.strip():
    st.warning("Type a name first.")

if split_pressed:
    bill = {"total": total, "friends": friends, "payer": payer or ""}
    try:
        reply = httpx2.post(BACKEND, json=bill, timeout=5)
    except httpx2.RequestError:
        st.error("Can't reach the backend. Start the app again with: uv run start.py")
    else:
        if reply.status_code == 200:
            answer = reply.json()
            st.subheader("Shares")
            for share in answer["shares"]:
                st.text(f"{share['name']}: ₹{share['amount']}")
            st.subheader("Who owes what")
            for debt in answer["debts"]:
                st.text(f"{debt['name']} owes {answer['payer']} ₹{debt['amount']}")
            if not answer["debts"]:
                st.text("Nobody owes anything.")
        elif reply.status_code == 400:
            st.error(as_typed(reply.json()["detail"]))
        else:
            st.error("Something went wrong. Look at the terminal window for details.")
