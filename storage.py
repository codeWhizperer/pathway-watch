"""Everything that touches the database."""
import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

from match import PATHWAY_NAMES

load_dotenv()


def connect():
    """Open a connection. Every row comes back as a dictionary."""
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


# --- Updates ---------------------------------------------------------------

def save_update(conn, update):
    """Save one update. Return True if it is new, False if already saved."""
    row = conn.execute(
        """
        INSERT INTO updates (title, link, source, summary, published_at)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (link) DO NOTHING
        RETURNING id
        """,
        (
            update["title"],
            update["link"],
            update["source"],
            update["summary"],
            update["published_at"],
        ),
    ).fetchone()
    return row is not None


def updates_without_text(conn):
    return conn.execute(
        "SELECT id, link FROM updates WHERE summary IS NULL OR summary = ''"
    ).fetchall()


def save_text(conn, update_id, text):
    conn.execute("UPDATE updates SET summary = %s WHERE id = %s", (text, update_id))


# --- Users -----------------------------------------------------------------

USER_WITH_PATHWAYS = """
    SELECT u.*,
           ARRAY(SELECT pathway_id FROM user_pathways WHERE user_id = u.id) AS pathways,
           COALESCE(u.last_message_at > now() - interval '23 hours 55 minutes', false) AS can_message
    FROM users u
"""


def get_active_users(conn):
    """Everyone who has finished signing up and has not paused."""
    return conn.execute(
        USER_WITH_PATHWAYS
        + "WHERE u.phone IS NOT NULL AND u.signup_step IS NULL AND NOT u.paused"
    ).fetchall()


def get_user(conn, phone):
    """Find one person, and hold their row so two messages can't clash."""
    return conn.execute(
        USER_WITH_PATHWAYS + "WHERE u.phone = %s FOR UPDATE OF u", (phone,)
    ).fetchone()


def create_user(conn, phone):
    conn.execute(
        "INSERT INTO users (phone, signup_step) VALUES (%s, 0) ON CONFLICT DO NOTHING",
        (phone,),
    )


def delete_user(conn, user_id):
    """Erase a person. Their pathways and alerts go too."""
    conn.execute("DELETE FROM users WHERE id = %s", (user_id,))


def set_last_message(conn, user_id):
    conn.execute("UPDATE users SET last_message_at = now() WHERE id = %s", (user_id,))


def set_step(conn, user_id, step):
    conn.execute("UPDATE users SET signup_step = %s WHERE id = %s", (step, user_id))


def set_paused(conn, user_id, paused):
    conn.execute("UPDATE users SET paused = %s WHERE id = %s", (paused, user_id))


def save_answer(conn, user_id, key, answer):
    """Save one sign-up answer in the right column."""
    if key == "status":
        status = answer.lower()
        next_status = "worker" if status == "student" else None
        conn.execute(
            "UPDATE users SET status = %s, next_status = %s WHERE id = %s",
            (status, next_status, user_id),
        )
    elif key == "province":
        conn.execute("UPDATE users SET province = %s WHERE id = %s", (answer, user_id))
    elif key == "would_move_to":
        conn.execute("UPDATE users SET would_move_to = %s WHERE id = %s", (answer, user_id))
    elif key == "citizenship":
        conn.execute("UPDATE users SET citizenship = %s WHERE id = %s", (answer or None, user_id))
    elif key == "pathways":
        conn.execute("DELETE FROM user_pathways WHERE user_id = %s", (user_id,))
        for pathway_id, name in PATHWAY_NAMES.items():
            if name in answer:
                conn.execute(
                    "INSERT INTO user_pathways (user_id, pathway_id) VALUES (%s, %s)",
                    (user_id, pathway_id),
                )


# --- Alerts ----------------------------------------------------------------

def updates_to_judge(conn, user_id):
    """Updates that have text and have not been judged for this person."""
    return conn.execute(
        """
        SELECT id, title, link, summary
        FROM updates
        WHERE summary <> ''
          AND NOT EXISTS (
              SELECT 1 FROM alerts
              WHERE alerts.update_id = updates.id AND alerts.user_id = %s
          )
        ORDER BY published_at DESC
        """,
        (user_id,),
    ).fetchall()


def save_alert(conn, user_id, update_id, level, reason):
    conn.execute(
        """
        INSERT INTO alerts (user_id, update_id, level, reason)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT DO NOTHING
        """,
        (user_id, update_id, level, reason),
    )


def forget_unsent(conn, user_id):
    """Clear old decisions, so everything is judged again with new answers."""
    conn.execute("DELETE FROM alerts WHERE user_id = %s AND sent_at IS NULL", (user_id,))


def unsent_alerts(conn, user_id):
    return conn.execute(
        """
        SELECT a.update_id, a.reason, u.title, u.link
        FROM alerts a
        JOIN updates u ON u.id = a.update_id
        WHERE a.user_id = %s AND a.level = 'alert' AND a.sent_at IS NULL
        ORDER BY u.published_at DESC
        LIMIT 10
        """,
        (user_id,),
    ).fetchall()


def mark_sent(conn, user_id, update_ids):
    conn.execute(
        "UPDATE alerts SET sent_at = now() WHERE user_id = %s AND update_id = ANY(%s)",
        (user_id, update_ids),
    )


# --- Incoming messages -----------------------------------------------------

def is_new_message(conn, message_id):
    """True the first time we see a message, False if WhatsApp repeats it."""
    row = conn.execute(
        "INSERT INTO received (message_id) VALUES (%s) ON CONFLICT DO NOTHING RETURNING message_id",
        (message_id,),
    ).fetchone()
    return row is not None
