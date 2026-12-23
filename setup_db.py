"""Create or update the database tables. Safe to run at any time."""
from pathlib import Path

from storage import connect

with connect() as conn:
    conn.execute(Path(__file__).with_name("schema.sql").read_text())
print("Database is ready")
