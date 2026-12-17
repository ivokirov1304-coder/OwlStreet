# Owlstreet

Market information for everyday traders: an economic calendar with live countdowns, charts for forex, indexes, metals, energy, rates and crypto, and company profiles built from SEC filings.

This is the first prototype. It is a static website: no server, no database and no API keys.

## Pages

| Page | What it shows |
| --- | --- |
| Home (`#home`) | Next high-impact event, a chart, crypto movers, latest company filings and the high-impact countdown queue |
| Calendar (`#calendar`) | This week's Forex Factory economic calendar, filterable by impact and currency |
| Charts (`#markets`) | 94 markets. **Live** mode embeds TradingView's free chart (1 minute to monthly). **History** mode draws our own daily data with Lightweight Charts |
| Companies (`#company-aapl` and so on) | Live share price, quarterly revenue, profit and EPS, SEC filings and a supply chain sketch |

Settings (gear icon) holds the time zone, 12/24-hour clock, logo and colour style, and display options. They are saved in the visitor's browser.

## How the data works

`build_data.py` downloads free, keyless data and writes `site/data.js`:

| Source | Used for |
| --- | --- |
| Forex Factory weekly feed (nfs.faireconomy.media) | Economic calendar |
| ECB euro reference rates | About 30 currencies, daily |
| FRED (St. Louis Fed) CSV downloads | Stock indexes, oil and gas, US yields, VIX, monthly IMF metal and farm prices |
| CoinGecko public API | Crypto prices; gold and silver through the PAX Gold and Kinesis Silver tokens |
| SEC EDGAR | Company details, filings and XBRL financials |

Each source's last good result is kept in `cache/`, so one failing source does not empty the page.

The GitHub Actions workflow in `.github/workflows/pages.yml` runs the script every hour and on every push, then publishes `site/` to GitHub Pages.

Live charts are TradingView widgets. They load straight from TradingView in the visitor's browser and must keep the TradingView attribution link under the chart.

## Run it locally

```bash
python3 build_data.py      # refresh site/data.js (needs curl for FRED)
open site/index.html       # or just double-click it
```

## Keys and licences

- There are no API keys in this repository. If a keyed source is added later (for example Finnhub or Twelve Data), keep the key in a GitHub Actions secret or a server-side proxy. Never put it in `site/`, because everything there is public.
- The free data plans used here are for personal or non-commercial use. Move to licensed data before charging for the site.
- The site is information only, not investment advice.
