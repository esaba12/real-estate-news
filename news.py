# news.py

import datetime as dt
import re
import feedparser
from newspaper import Article
from dotenv import load_dotenv

load_dotenv()  #for api keys

LOOKBACK_DAYS = 7

# RSS feeds for LA & national commercial real estate
# CHANGE THESE LINKS TO CHANGE DEMOGRAPHIC
RSS_FEEDS = [
    "https://www.bisnow.com/rss/commercial-real-estate-los-angeles",
    "https://www.bisnow.com/rss/national",
    "https://www.globest.com/feeds/rss/?id=42757",   # LA
    "https://www.globest.com/feeds/rss/?id=65256",   # National
]

# Keywords to identify specific-deal stories -- ensuring market-based summary rather than deal based
DEAL_KEYWORDS = {
    "sale", "acquisition", "leased", "deal", "transaction",
    "funding", "closed", "brokered"
}

# Whole-word match, so "ideal" or "wholesale" doesn't trip "deal" / "sale".
_DEAL_RE = re.compile(r"\b(?:" + "|".join(sorted(DEAL_KEYWORDS)) + r")\b")


def is_deal_title(title: str) -> bool:
    return bool(_DEAL_RE.search(title.lower()))


def get_weekly_articles():
    """
    Fetches all articles published in the past 7 days from the defined RSS feeds,
    excluding deal-specific stories. Returns a list of dicts:
      [{
         "title": str,
         "text": str,
         "url": str,
         "published": ISO8601 timestamp
       }, ...]
    """
    # Computed per call: in --schedule mode the process stays up for weeks, so a
    # module-level cutoff would freeze at start-up and widen the window every run.
    cutoff = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(days=LOOKBACK_DAYS)
    articles = []
    for url in RSS_FEEDS:
        feed = feedparser.parse(url)
        for entry in feed.entries:
            # Some entries have no parseable date; skip them instead of crashing the run.
            if not getattr(entry, "published_parsed", None):
                continue
            published = dt.datetime(*entry.published_parsed[:6])
            if published >= cutoff:
                if is_deal_title(entry.title):
                    continue
                art = Article(entry.link)
                try:
                    art.download()
                    art.parse()
                except Exception as exc:  # paywalls, timeouts, 403s: skip that article only
                    print(f"Skipping {entry.link}: {exc}")
                    continue
                articles.append({
                    "title": entry.title,
                    "text": art.text,
                    "url": entry.link,
                    "published": published.isoformat()
                })
    return articles


if __name__ == "__main__":
    for a in get_weekly_articles():
        date = a["published"][:10]
        print(f"- {a['title']} ({date})\n  {a['url']}\n")
