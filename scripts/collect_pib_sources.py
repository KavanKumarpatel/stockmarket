#!/usr/bin/env python3
"""Collect official PIB RSS headlines into a review inbox; never auto-publish them."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "content" / "source-inbox"
FEED_URL = "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=1"
HEADERS = {"User-Agent": "CCE-Current-Affairs-SourceCollector/1.0 (+educational project)"}

def main() -> None:
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    document = {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_feed": FEED_URL,
        "review_status": "pending",
        "items": [],
        "editorial_note": "Review source and event date independently. Do not publish this inbox automatically."
    }
    try:
        request = urllib.request.Request(FEED_URL, headers=HEADERS)
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read()
        root = ET.fromstring(payload)
        items = []
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            description = (item.findtext("description") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            if not title or not link.startswith("https://"):
                continue
            try:
                published = parsedate_to_datetime(pub_date).astimezone(timezone.utc).isoformat() if pub_date else None
            except (TypeError, ValueError):
                published = None
            items.append({
                "title": title,
                "url": link,
                "published_at_utc": published,
                "description_excerpt": description[:700],
                "source": "Press Information Bureau (PIB)"
            })
        items.sort(key=lambda item: item.get("published_at_utc") or "", reverse=True)
        document["items"] = items[:40]
        document["review_status"] = "pending_review"
    except Exception as exc:
        document["review_status"] = "source_unavailable"
        document["error"] = f"{type(exc).__name__}: {exc}"
        print(f"PIB source collection unavailable: {document['error']}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    output = OUT_DIR / f"{today}.json"
    output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(document['items'])} PIB source candidates to {output.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
