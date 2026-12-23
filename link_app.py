import os

import requests
from dotenv import load_dotenv

load_dotenv()

URL = "https://graph.facebook.com/v25.0/1533193888720783/subscribed_apps"
HEADERS = {"Authorization": f"Bearer {os.environ['WHATSAPP_TOKEN']}"}

print("Before:", requests.get(URL, headers=HEADERS, timeout=30).json())
print("Link:  ", requests.post(URL, headers=HEADERS, timeout=30).json())
print("After: ", requests.get(URL, headers=HEADERS, timeout=30).json())