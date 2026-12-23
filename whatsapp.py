"""Send messages through WhatsApp."""
import os

import requests
from dotenv import load_dotenv

load_dotenv()

API = "https://graph.facebook.com/v25.0"


def send_text(to, text):
    """Send a message. Only allowed within 24 hours of the person's last message."""
    response = requests.post(
        f"{API}/{os.environ['WHATSAPP_PHONE_ID']}/messages",
        headers={"Authorization": f"Bearer {os.environ['WHATSAPP_TOKEN']}"},
        json={
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        },
        timeout=30,
    )
    if not response.ok:
        raise RuntimeError(f"WhatsApp refused the message: {response.text}")
