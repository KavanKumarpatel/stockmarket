#!/usr/bin/env python3
"""Fetch public Yahoo Finance chart quotes and write a timestamped JSON snapshot.

This uses an unofficial public endpoint. Availability, accuracy and delay are
controlled by the source; it is not an exchange-authorised real-time feed.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "data" / "market.json"
SYMBOLS = {
    "NIFTY 50": "^NSEI",
    "NIFTY BANK": "^NSEBANK",
    "SENSEX": "^BSESN",
    "INDIA VIX": "^INDIAVIX",
    "S&P 500": "^GSPC",
    "NASDAQ": "^IXIC",
    "USD/INR": "INR=X",
    "BRENT CRUDE": "BZ=F",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; StockResearchDashboard/1.0)",
    "Accept": "application/json,text/plain,*/*",
}

def fetch(symbol):
    encoded = urllib.parse.quote(symbol, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range=1d&interval=1m"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    result = payload.get("chart", {}).get("result")
    if not result:
        error = payload.get("chart", {}).get("error") or {}
        raise RuntimeError(error.get("description") or "No quote returned")
    item = result[0]
    meta = item.get("meta", {})
    timestamps = item.get("timestamp") or []
    quote = ((item.get("indicators") or {}).get("quote") or [{}])[0]
    closes = quote.get("close") or []
    valid = [(ts, value) for ts, value in zip(timestamps, closes) if value is not None]
    price = meta.get("regularMarketPrice")
    market_ts = meta.get("regularMarketTime")
    if valid:
        market_ts, price = valid[-1]
    if price is None:
        raise RuntimeError("Latest price is unavailable")
    previous = meta.get("chartPreviousClose") or meta.get("previousClose")
    change = round(float(price) - float(previous), 2) if previous else None
    pct = round((float(price) - float(previous)) / float(previous) * 100, 2) if previous else None
    return {
        "symbol": symbol,
        "price": round(float(price), 2),
        "change": change,
        "change_percent": pct,
        "currency": meta.get("currency"),
        "exchange": meta.get("fullExchangeName") or meta.get("exchangeName"),
        "market_timestamp": datetime.fromtimestamp(market_ts, timezone.utc).isoformat() if market_ts else None,
        "source": "Yahoo Finance chart endpoint",
        "source_url": url,
        "status": "ok",
    }

def main():
    now = datetime.now(timezone.utc).isoformat()
    old = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8")).get("quotes", {})
        except Exception:
            old = {}
    quotes = {}
    errors = {}
    for name, symbol in SYMBOLS.items():
        try:
            quotes[name] = fetch(symbol)
        except Exception as exc:
            # Preserve last successful value but mark it stale/error; never invent a quote.
            previous = old.get(name, {})
            quotes[name] = {**previous, "status": "stale" if previous.get("price") is not None else "unavailable",
                            "error": str(exc), "last_attempt_utc": now}
            errors[name] = str(exc)
        time.sleep(0.35)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    document = {
        "updated_at_utc": now,
        "source": "Yahoo Finance public chart endpoint (unofficial; delay not guaranteed)",
        "refresh_interval_minutes": 15,
        "quotes": quotes,
        "errors": errors,
        "disclaimer": "Not an authorised exchange feed. Values may be delayed, incomplete or unavailable.",
    }
    OUT.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}; successful quotes: {sum(1 for q in quotes.values() if q.get('status') == 'ok')}/{len(quotes)}")
    if not any(q.get("price") is not None for q in quotes.values()):
        sys.exit("No market quotes were available; existing stale values were preserved if present.")

if __name__ == "__main__":
    main()
