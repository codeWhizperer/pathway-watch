"""The daily job: collect news, match it to everyone, and send it."""
import time

from alerts import match_user, send_alerts
from collect import collect_ircc_news, collect_ircc_notices, fetch_text
from storage import (
    connect,
    get_active_users,
    save_text,
    save_update,
    unsent_alerts,
    updates_without_text,
)

SOURCES = [collect_ircc_news, collect_ircc_notices]


def collect_all():
    """Collect from every source and save anything new."""
    for collect in SOURCES:
        try:
            updates = collect()
        except Exception as error:
            print(f"WARNING: {collect.__name__} failed: {error}")
            continue

        with connect() as conn:
            new_updates = [u for u in updates if save_update(conn, u)]
        print(f"{collect.__name__}: checked {len(updates)}, new {len(new_updates)}")


def fill_missing_text():
    """Download the text of any update that only has a title."""
    with connect() as conn:
        missing = updates_without_text(conn)
        for number, update in enumerate(missing, start=1):
            print(f"Reading notice {number} of {len(missing)}")
            try:
                save_text(conn, update["id"], fetch_text(update["link"]))
                conn.commit()
            except Exception as error:
                conn.rollback()
                print(f"WARNING: no text for {update['link']}: {error}")
            time.sleep(1)


def alert_everyone():
    """Match and send, one person at a time, so one problem never stops the rest."""
    with connect() as conn:
        for user in get_active_users(conn):
            try:
                match_user(conn, user)
                conn.commit()

                if user["can_message"]:
                    print(f"User {user['id']}: sent {send_alerts(conn, user)}")
                    conn.commit()
                else:
                    waiting = len(unsent_alerts(conn, user["id"]))
                    print(f"User {user['id']}: {waiting} waiting until they write to us")
            except Exception as error:
                conn.rollback()
                print(f"WARNING: user {user['id']} failed: {error}")


if __name__ == "__main__":
    collect_all()
    fill_missing_text()
    alert_everyone()
