"""Headlines from the Google News RSS feed (no API key)."""
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
import requests

def get_news(query, limit=8):
    url = f"https://news.google.com/rss/search?q={quote_plus(query + ' when:7d')}&hl=en-IN&gl=IN&ceid=IN:en"
    r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    items = []
    for item in ET.fromstring(r.content).iter("item"):
        items.append({"title": item.findtext("title", ""), "link": item.findtext("link", ""),
                      "date": parsedate_to_datetime(item.findtext("pubDate"))})
    return sorted(items, key=lambda x: x["date"], reverse=True)[:limit]
