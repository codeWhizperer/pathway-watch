"""Collect immigration news from official sources."""
from datetime import date, datetime, timedelta
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import feedparser
import requests
from bs4 import BeautifulSoup

DAYS_BACK = 270
TORONTO = ZoneInfo("America/Toronto")
NOTICES_PAGE = "https://www.canada.ca/en/immigration-refugees-citizenship/news/notices.html"


def build_feed_url():
    """Ask only for news from the last DAYS_BACK days."""
    since = date.today() - timedelta(days=DAYS_BACK)
    return (
        "https://api.io.canada.ca/io-server/gc/news/en/v2"
        "?dept=departmentofcitizenshipandimmigration"
        "&sort=publishedDate&orderBy=desc"
        f"&publishedDate%3E={since}&pick=50&format=atom"
    )


def collect_ircc_news():
    """Return the latest IRCC news as a list of dictionaries."""
    feed = feedparser.parse(build_feed_url())

    if not feed.entries:
        raise RuntimeError("The IRCC feed came back empty")

    updates = []
    for entry in feed.entries:
        updates.append({
            "title": entry.title,
            "link": entry.link,
            "source": "ircc_news",
            "summary": entry.get("summary", ""),
            "published_at": entry.updated,
        })
    return updates


def read_date(text):
    """Turn 'December 18, 2026' into a real date."""
    return datetime.strptime(text, "%B %d, %Y").replace(tzinfo=TORONTO)


def collect_ircc_notices():
    """Return recent IRCC notices as a list of dictionaries."""
    response = requests.get(NOTICES_PAGE, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    oldest = date.today() - timedelta(days=DAYS_BACK)

    updates = []
    for a in soup.find_all("a", href=True):
        title = a.get_text(" ", strip=True)
        if not title.startswith("Notice"):
            continue

        # The date sits right after the title, e.g. "Notice – ... December 18, 2026"
        around = a.parent.get_text(" ", strip=True)
        try:
            published_at = read_date(around.replace(title, "", 1).strip())
        except ValueError:
            print("Could not read the date for:", title)
            continue

        # Newest come first, so everything after this is older too
        if published_at.date() < oldest:
            break

        updates.append({
            "title": title,
            "link": urljoin(NOTICES_PAGE, a["href"]),
            "source": "ircc_notices",
            "summary": "",
            "published_at": published_at,
        })

    if not updates:
        raise RuntimeError("No notices found. The page layout may have changed.")
    return updates


def fetch_text(link):
    """Return the main text of a notice, up to 3,000 characters."""
    response = requests.get(link, timeout=30)
    response.raise_for_status()
    main = BeautifulSoup(response.text, "html.parser").find("main")
    if main is None:
        raise RuntimeError("Could not find the main text")

    parts = [p.get_text(" ", strip=True) for p in main.find_all(["p", "li"])]
    text = " ".join(part for part in parts if part)
    if not text:
        raise RuntimeError("The page had no readable text")
    return text[:3000]


if __name__ == "__main__":
    for update in collect_ircc_news() + collect_ircc_notices():
        print(update["published_at"], update["title"])
