# Stock Market Intelligence

A modular Indian equities research dashboard. Initial public site is a UI scaffold; it does not yet display verified live market data or investment signals.

## Planned modules
Pre-market outlook, intraday scanner, short-term/swing research, long-term fundamentals, ownership disclosures, order-book data, portfolio/risk, news/events and backtesting.

## Data integrity
Manual website research is not unlimited: websites may rate-limit, block automation, change markup or restrict scraping. Every observation must carry source URL, fetch time, market timestamp when available and freshness. Unknown values remain null. Do not infer order-book depth from price/volume or treat quarterly shareholding as daily FII/DII flow.

JSON is the local canonical store. Never commit broker credentials or personal account data. Start with paper trading; no automated live orders.

## GitHub Pages
A GitHub Actions workflow publishes the static dashboard from `web/` to GitHub Pages after Pages is configured to use GitHub Actions in repository Settings > Pages.