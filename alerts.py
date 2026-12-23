"""Match news to a person, and send it to them. Used by main.py and server.py."""
from match import judge
from message import build_message
from storage import mark_sent, save_alert, unsent_alerts, updates_to_judge
from whatsapp import send_text


def match_user(conn, user):
    """Decide what each new update means for this person."""
    for update in updates_to_judge(conn, user["id"]):
        level, reason = judge(update, user)
        save_alert(conn, user["id"], update["id"], level, reason)


def send_alerts(conn, user):
    """Send this person's waiting alerts. Return how many were sent."""
    alerts = unsent_alerts(conn, user["id"])
    if alerts:
        send_text(user["phone"], build_message(alerts))
        mark_sent(conn, user["id"], [alert["update_id"] for alert in alerts])
    return len(alerts)
