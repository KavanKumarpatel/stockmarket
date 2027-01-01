#!/usr/bin/env python3
"""Fetch a best-effort public market snapshot.

Yahoo Finance's public chart endpoint is unofficial and may be delayed,
rate-limited or unavailable. This is not an exchange-authorised live feed.
"""
import json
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
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "en-US,en;q=0.9",
}

def request_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def fetch(symbol):
    encoded = urllib.parse.quote(symbol, safe="")
    errors = []
    for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
        for interval, period in (("1m", "1d"), ("1d", "5d")):
            url = f"https://{host}/v8/finance/chart/{encoded}?range={period}&interval={interval}"
            try:
                payload = request_json(url)
                result = payload.get("chart", {}).get("result")
                if not result:
                    detail = (payload.get("chart", {}).get("error") or {}).get("description") or "No quote returned"
                    raise RuntimeError(detail)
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
                    raise RuntimeError("Latest price missing in response")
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
                    "source": "Yahoo Finance public chart endpoint",
                    "source_url": url,
                    "status": "ok",
                }
            except Exception as exc:
                errors.append(f"{host} {interval}: {type(exc).__name__}: {exc}")
    raise RuntimeError(" | ".join(errors))

def main():
    attempted = datetime.now(timezone.utc).isoformat()
    old = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8")).get("quotes", {})
        except Exception:
            old = {}
    quotes, errors = {}, {}
    for name, symbol in SYMBOLS.items():
        try:
            quotes[name] = fetch(symbol)
        except Exception as exc:
            previous = old.get(name, {})
            quotes[name] = {
                **previous,
                "status": "stale" if previous.get("price") is not None else "unavailable",
                "error": str(exc),
                "last_attempt_utc": attempted,
            }
            errors[name] = str(exc)
        time.sleep(0.5)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    document = {
        "updated_at_utc": attempted,
        "source": "Yahoo Finance public chart endpoint (unofficial; delay not guaranteed)",
        "refresh_interval_minutes": 15,
        "quotes": quotes,
        "errors": errors,
        "successful_quotes": sum(1 for q in quotes.values() if q.get("status") == "ok"),
        "total_symbols": len(SYMBOLS),
        "disclaimer": "Not an authorised exchange feed. Values may be delayed, incomplete or unavailable.",
    }
    OUT.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"updated_at_utc": attempted, "successful_quotes": document["successful_quotes"], "errors": errors}, indent=2))
    # Exit successfully even when provider data is unavailable so the dashboard
    # can show a timestamped diagnostic instead of remaining silently empty.

if __name__ == "__main__":
    main()
