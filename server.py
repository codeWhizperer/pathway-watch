"""Receive WhatsApp messages: sign people up and answer their commands."""
import hashlib
import hmac
import os

from flask import Flask, request

from alerts import match_user, send_alerts
from signup import QUESTIONS, read_answer, show
from storage import (
    connect,
    create_user,
    delete_user,
    forget_unsent,
    get_user,
    is_new_message,
    save_answer,
    set_last_message,
    set_paused,
    set_step,
)
from whatsapp import send_text

app = Flask(__name__)

HELP = (
    "Send UPDATES to check for news, PROFILE to change your answers, "
    "STOP to pause, or DELETE to erase your details."
)


@app.get("/")
def home():
    return "Pathway Watch is running"


@app.get("/webhook")
def verify():
    """Meta calls this once, to check that the address is ours."""
    if request.args.get("hub.verify_token") == os.environ["WHATSAPP_VERIFY_TOKEN"]:
        return request.args.get("hub.challenge", "")
    return "Wrong token", 403


def is_from_meta(body, signature):
    """Meta signs every message with our app secret. Reject anything else."""
    secret = os.environ["WHATSAPP_APP_SECRET"].encode()
    expected = "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@app.post("/webhook")
def receive():
    """Meta calls this every time someone writes to us."""
    if not is_from_meta(request.get_data(), request.headers.get("X-Hub-Signature-256", "")):
        return "Bad signature", 403

    for entry in request.get_json().get("entry", []):
        for change in entry.get("changes", []):
            for message in change["value"].get("messages", []):
                try:
                    with connect() as conn:
                        if is_new_message(conn, message["id"]):
                            text = message.get("text", {}).get("body", "")
                            handle(conn, message["from"], text)
                except Exception as error:
                    # Nothing was saved, so the person can simply send it again
                    print(f"WARNING: could not answer a message: {error}")
    return "ok"


def handle(conn, phone, text):
    """Decide what to do with one message."""
    user = get_user(conn, phone)
    if user is None:
        create_user(conn, phone)
        user = get_user(conn, phone)
        set_last_message(conn, user["id"])
        send_text(phone, show(0))
        return

    set_last_message(conn, user["id"])
    command = text.strip().lower()

    if command == "delete":
        delete_user(conn, user["id"])
        send_text(phone, "Done. I've erased your details. Send hi to start again.")
    elif command == "stop":
        set_paused(conn, user["id"], True)
        send_text(phone, "Paused. Send START to get updates again.")
    elif command == "start" and user["paused"]:
        set_paused(conn, user["id"], False)
        send_text(phone, "Welcome back! " + HELP)
    elif user["paused"]:
        send_text(phone, "You're paused. Send START to get updates again.")
    elif user["signup_step"] is not None:
        continue_signup(conn, user, text)
    elif command == "profile":
        set_step(conn, user["id"], 1)
        send_text(phone, show(1))
    else:
        match_user(conn, user)
        if send_alerts(conn, user) == 0:
            send_text(phone, "Nothing new for you right now. " + HELP)


def continue_signup(conn, user, text):
    """Save one answer and ask the next question."""
    phone, step = user["phone"], user["signup_step"]
    key = QUESTIONS[step]["key"]
    answer = read_answer(step, text)

    if answer is None:
        send_text(phone, "Sorry, I didn't get that.\n\n" + show(step))
        return
    if key == "consent" and answer == "No":
        delete_user(conn, user["id"])
        send_text(phone, "No problem, I haven't kept anything. Send hi if you change your mind.")
        return

    save_answer(conn, user["id"], key, answer)
    if step + 1 < len(QUESTIONS):
        set_step(conn, user["id"], step + 1)
        send_text(phone, show(step + 1))
        return

    set_step(conn, user["id"], None)
    send_text(phone, "You're all set! I'll message you when something affects you. " + HELP)
    forget_unsent(conn, user["id"])
    user = get_user(conn, phone)
    match_user(conn, user)
    send_alerts(conn, user)

@app.get("/privacy")
def privacy():
    return """
    <h1>Pathway Watch: privacy</h1>
    <p>We save your phone number, status, province, citizenship, the provinces
    you would move to and the pathways you are considering. We use them only
    to choose which immigration news to send you.</p>
    <p>We don't sell your details. Messages are delivered by WhatsApp, and our
    data is stored with our hosting provider.</p>
    <p>Send DELETE on WhatsApp at any time to erase your details.</p>
    <p>Pathway Watch is a personal project. It is not affiliated with the
    Government of Canada and does not give immigration advice.</p>
    <p>Contact: ademolakelvin.dev@gmail.com</p>
    """


if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5050)))
