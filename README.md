# Owlstreet

Market information for everyday traders: one calendar for economic events, company earnings and IPOs, live countdowns, charts for forex, indexes, metals, energy, rates and crypto, company profiles built from SEC filings, and official news.

This is the first prototype. It is a static website: no server, no database and no API keys.

## Pages

| Page | What it shows |
| --- | --- |
| Home (`#home`) | A market summary laid out like TradingView's home page: a featured chart (the S&P 500 first, through TradingView's widget, or any of our own markets), the next high-impact event with a countdown beside it, then the week as seven day boxes in a row (Monday to Sunday) with each day's economic events and bank holidays: the week with the next thing still to come, with arrows to move between weeks; on phones the boxes scroll sideways. The impact, bank holiday and currency filters sit above the next event, always shown, tiles for the whole crypto market, the US dollar index and the US yield curve, then crypto movers and the latest company filings. The watchlist sits on the right (under the events on phones), laid out like TradingView's: each visitor's own list of stocks (the 159 companies on the earnings calendar), indexes, currencies, commodities and coins, saved in their browser. TradingView's ticker list (a web component, `tv-tickers`) shows each one's price and day's change on the hosted site; inside the Claude preview our own daily prices fill in. "+" opens Add symbol (search and a tab for each kind), Edit removes symbols and changes their order (drag, or the arrow keys), and clicking a symbol shows it on the featured chart, with its details under the list (next earnings and last EPS for a stock; last price and 1 week to 1 year changes for our markets) |
| Calendar (`#calendar`) | One month grid for economic events, the earnings reports of about 160 large US companies, and US IPOs from SEC filings (tabs All, Economic, Earnings and IPOs). Filter by impact and currency, search everything, and click a day for its full list. Links can open a tab and a day, for example `#calendar-earnings-2027-01-28` or `#calendar-ipos-2026-11-19` |
| Charts (`#markets`) | 88 markets, drawn by us with Lightweight Charts in the site's colour theme, as an area, a line or candles. Crypto, gold and silver go down to 5-minute prices (1D) and hourly prices (1W to 3M) from CoinGecko, loaded in the visitor's browser when the chart opens. Their candles at 1D, 1W and 1M are CoinGecko's own 30-minute and 4-hour candles, with each period's true high and low as wicks. Everything else is daily or monthly, the finest its free source publishes, so its candles are at least a week (or a quarter) long: a candle needs several prices inside it to have wicks |
| News (`#news`, `#news-banks`, `#news-statistics`, `#news-companies`, `#news-watchlist`) | Headlines from the last 30 days: central bank releases (Fed, ECB, Bank of England, Bank of Japan, Bank of Canada, SNB, RBNZ), statistics releases (BEA, Census, ONS), and the companies' 8-K, 10-Q and 10-K filings. Search, and a tab for the watchlist's companies. Only the headline and a link to the source |
| Companies (`#company-aapl` and so on) | All 159 companies on the earnings calendar: quarterly revenue, profit and EPS, cash, the next earnings date, recent SEC filings and insider trade reports. 18 of them also have a supply chain map (Apple, Microsoft, NVIDIA, Tesla, Amazon, Alphabet, Broadcom, AMD, Micron, Qualcomm, Intel, Meta, Netflix, Oracle, Walmart, Costco, Nike and Boeing): named suppliers, revenue by product and by region, and big customers, from the latest 10-K and the company's own news releases or filings |

Settings (gear icon) holds the time zone, 12/24-hour clock, logo and colour style, and display options. They are saved in the visitor's browser.

## How the data works

`build_data.py` downloads free, keyless data and writes `site/data.js`:

| Source | Used for |
| --- | --- |
| Central banks and national statistics agencies (list below) | Economic calendar: release times and actual figures |
| ECB euro reference rates | About 30 currencies, daily |
| FRED (St. Louis Fed) CSV downloads | Stock indexes, oil and gas, US yields, VIX, monthly IMF metal and farm prices, and the US Treasury yield curve on Home (Federal Reserve H.15, 1 month to 30 years) |
| GOV.UK bank holidays (England and Wales) and Japan's Cabinet Office list of national holidays | UK and Japan bank holidays on Home, read on every build; the other six currencies' bank holidays follow the published rules of the Fed (K.8), the ECB (TARGET closing days), the Bank of Canada, the NSW Government, Employment New Zealand and SIX (see `holiday_sources.py`) |
| CoinGecko public API | Crypto prices; gold and silver through the PAX Gold and Kinesis Silver tokens; the whole crypto market's value on Home (`/global`) |
| Official news feeds (RSS) | News headlines: Federal Reserve, ECB, Bank of England, Bank of Japan, Bank of Canada, Swiss National Bank, Reserve Bank of New Zealand, BEA, Census Bureau, ONS |
| SEC EDGAR | Company details, filings, XBRL financials, past and expected earnings dates, and IPO filings (full-text search) |

Each source's last good result is kept in `cache/`, so one failing source does not empty the page.

### Economic calendar

The economic calendar uses official sources only, in `calendar_sources.py`. It shows release times and actual figures; it has no forecasts, because official sources don't publish them. The High, Medium and Low impact ratings are our own.

| Source | Dates | Actual figures |
| --- | --- | --- |
| Federal Reserve (FOMC) | typed in | target range, from each statement |
| ECB | typed in | deposit facility rate (ECB data portal) |
| Bank of England | typed in | Bank Rate (Bank of England database) |
| Bank of Canada | typed in | policy rate (Valet API) |
| Swiss National Bank | typed in | policy rate (SNB data portal, monthly, so it fills in about a month later) |
| Bank of Japan, RBA, RBNZ | typed in | dates only for now |
| U.S. Bureau of Labor Statistics | typed in | CPI and core CPI y/y, payrolls, unemployment, PPI m/m, JOLTS (BLS API v1) |
| U.S. Bureau of Economic Analysis | BEA calendar feed | dates only for now |
| U.S. Census Bureau | economic indicator calendar page | dates only for now |
| Eurostat | euro indicators calendar feed | dates only for now; the feed has days but not times, so times show with ≈ |
| Office for National Statistics | ONS release calendar API | CPI y/y, unemployment rate |
| Statistics Canada | key indicators schedule | CPI y/y, unemployment rate |
| Australian Bureau of Statistics | release calendar pages | dates only for now |

**Once a year, add the next year's typed-in dates.** The central banks and BLS turn scripts away from their schedule pages (or have no feed), so their dates are in `BANKS` and `BLS` at the top of `calendar_sources.py`. Each bank publishes next year's meetings in the summer or autumn, and BLS publishes its schedule in the autumn. The page shows "The official calendars don't reach this day yet" past the last date.

Each source is fetched on its own. If one fails, the last good copy of that source is kept and the rest still update. Dates refresh every few hours, and figures refresh right after a release and every 6 hours. The site lists each source with the credit its licence asks for and a link to its terms, under the calendar ("Sources and licences").

Licence notes for when the site charges money: the Bank of Japan asks to be contacted about commercial use, the SNB's copyrighted publications are non-commercial only (its data is not), and the Bank of Canada asks that paying users be told its content is free on its website.

### Earnings dates

The SEC publishes what companies have reported, not when they will report next. So `build_data.py`:

1. finds each report from the past year (8-K filings with item 2.02, matched to the quarter's 10-Q or 10-K),
2. estimates the next one from last year's date for the same quarter, moved 52 weeks, or 53 when the company's financial year has an extra week.

On 1,216 reports from December 2024 to December 2026, the estimate was the exact day 55% of the time and within a week 97% of the time. The companies have not confirmed these dates, so the site always marks them as expected.

EPS is empty when a company doesn't file one figure for the whole company (for example Visa and Berkshire Hathaway), and when a later stock split means a quarter can't be compared with newer ones. Fourth-quarter EPS is the full year minus the first three quarters.

The company list is `EARNINGS` in `build_data.py`. This step makes about 320 requests and takes two to three minutes, so it only runs when its last good copy is more than 5 hours old.

### IPOs

The SEC doesn't publish when an IPO will price, and the exchanges' IPO calendars don't allow reuse, so the calendar shows only what companies have filed. `build_data.py` searches the SEC's full-text search for S-1 and F-1 registrations from the past 180 days that say the company has applied, or will apply, to list on an exchange, then reads each company's filing list for three steps:

1. filed to go public: the first S-1 (or F-1, for a company based abroad) of this offering,
2. cleared by the SEC: the EFFECT notice, after which pricing usually follows within days,
3. priced: the final prospectus (424B4 or 424B1), filed around the first trading day.

Companies that already file annual or quarterly reports are left out, as their offerings aren't IPOs, and so are commodity and crypto trusts. A withdrawn registration (RW) drops the company. Blank-check companies (SPACs, industry code 6770) are kept and marked. The All tab shows the last two steps; the IPOs tab also shows filings and a list of companies still waiting to price. The step runs when its last good copy is more than 6 hours old, and makes about 270 requests.

### News

`build_data.py` reads the official feeds in `NEWS_FEEDS` every hour and keeps the headlines from the past 30 days: headline, time and link only, so each release stays on its source's site. The reuse terms are the same as for the economic calendar, in `calendar_sources.py`. The Reserve Bank of Australia's and the BLS's feeds turn scripts away and are left out; Eurostat has no feed of its releases. Company news is built in the page from each company's latest SEC filings.

### Company pages

Each company in `EARNINGS` gets a page. `build_data.py` reads its SEC filing list and its XBRL figures one concept at a time, as the whole-company file runs to several megabytes for the biggest companies. Revenue is the tag with the biggest recent full year, since some companies also file a tag that holds only part of revenue; a bank's net revenue (after interest paid) wins when it files one. All 159 companies take about ten minutes, so each hourly run refreshes at most 40 of them, those whose copy is more than 12 hours old, oldest first (about three minutes).

The GitHub Actions workflow in `.github/workflows/pages.yml` runs the script every hour and on every push, then publishes `site/` to GitHub Pages.

The supply chain figures are typed in by hand, in `CHAIN` in `site/index.html`, because the SEC turns scripts away from the filing archive where the revenue breakdowns are. Update a company when its next 10-K is out: revenue by product and by region (this year and the year before, in $ millions) come from the revenue notes, and suppliers and customers only from what the 10-K, the company's own news releases, or a named partner's own SEC filing or release say, each with its source link. The page shows a note when a newer 10-K is listed in the company's filings.

Why no intraday prices for forex, indexes or stocks: no free source allows a public website to show them (see the providers' terms; the cheapest paid licence for public display is about $499 a month). CoinGecko's free keyless feed does allow it for crypto with a visible "Powered by CoinGecko" link, but it is meant for prototypes and allows about 5 requests a minute per visitor, so the page fetches only when a chart opens. A commercial launch needs a paid CoinGecko plan.

FRED series marked "Copyrighted: Pre-Approval Required" (the S&P 500, Nasdaq and Dow Jones indexes) are left out of our own charts until their owners give permission. Series marked "Citation Required" name their source next to the chart and in the footer.

The S&P 500, Nasdaq, Dow and other stock indexes, the "TradingView live" option on the Charts page, and the share price chart on company pages use TradingView's free chart widget, with TradingView's name and link kept on each chart as its terms ask. The widget refuses the official index feeds, so the index charts show FOREX.com, OANDA and Capital.com prices that follow each index, and the Nasdaq Composite shows the Fidelity fund that tracks it (ONEQ). The Dow Jones Transportation and Utilities averages and US Treasury yields have no chart there. TradingView's terms allow the widget on a free site; a paid Owlstreet would need an agreement with TradingView first. Every symbol was checked in the widget on 18 Dec 2026.

Charts are drawn with TradingView Lightweight Charts™ (Apache 2.0). Its licence asks for TradingView's notice and a link to tradingview.com, which are in the footer.

## Run it locally

```bash
python3 build_data.py      # refresh site/data.js (needs curl for FRED)
open site/index.html       # or just double-click it
```

## Keys and licences

- There are no API keys in this repository. If a keyed source is added later (for example Finnhub or Twelve Data), keep the key in a GitHub Actions secret or a server-side proxy. Never put it in `site/`, because everything there is public.
- Some free sources used here are for personal or non-commercial use (FRED's terms, used for the charts, among them). Check each source's terms, or move to licensed data, before charging for the site.
- The site is information only, not investment advice.
