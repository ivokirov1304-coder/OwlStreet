#!/usr/bin/env python3
"""Owlstreet prototype: fetch free market data into site/data.js.

Sources (all free, no API key):
  - Forex Factory weekly calendar feed (nfs.faireconomy.media)
  - ECB euro reference rates (daily history)
  - CoinGecko public API (top coins + 1y daily prices)
  - SEC EDGAR (company info, filings, XBRL financial facts)

Run:  python3 build_data.py   (writes site/data.js next to index.html)
"""
import csv, io, json, os, subprocess, sys, time, zipfile, datetime as dt
import urllib.request
from zoneinfo import ZoneInfo

UA = "Owlstreet-prototype (research use)"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "site", "data.js")
SOFIA = ZoneInfo("Europe/Sofia")


def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            print("  retry", url, e, file=sys.stderr)
            time.sleep(20 * (i + 1))
    raise RuntimeError("failed " + url)


def calendar():
    rows = json.loads(get("https://nfs.faireconomy.media/ff_calendar_thisweek.json"))
    try:  # next week's feed only exists late in the week
        rows += json.loads(get("https://nfs.faireconomy.media/ff_calendar_nextweek.json", tries=1))
    except Exception:
        pass
    out = []
    for r in rows:
        t = dt.datetime.fromisoformat(r["date"]).astimezone(SOFIA)
        out.append({"t": t.isoformat(), "cur": r["country"], "title": r["title"], "impact": r["impact"],
                    "fc": r.get("forecast", ""), "prev": r.get("previous", ""), "act": r.get("actual", "")})
    return out


def ecb():
    z = zipfile.ZipFile(io.BytesIO(get("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip")))
    text = z.read(z.namelist()[0]).decode()
    rd = list(csv.DictReader(io.StringIO(text)))
    keep = [k.strip() for k in rd[0].keys() if k.strip() and k.strip() != "Date"]
    cutoff = (dt.date.today() - dt.timedelta(days=3 * 365)).isoformat()
    series = {k: [] for k in keep}
    for r in rd:
        d = r["Date"].strip()
        if d < cutoff:
            continue
        for k in keep:
            v = (r.get(k) or r.get(" " + k) or "").strip()
            if v and v != "N/A":
                series[k].append([d, float(v)])
    return {k: sorted(v) for k, v in series.items() if len(v) > 100}


def crypto():
    top = json.loads(get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=15&page=1&price_change_percentage=24h,7d"))
    coins = [{"id": c["id"], "sym": c["symbol"].upper(), "name": c["name"], "price": c["current_price"],
              "cap": c["market_cap"], "vol": c["total_volume"], "ch24": c.get("price_change_percentage_24h"),
              "ch7": c.get("price_change_percentage_7d_in_currency")} for c in top]
    hist = {}
    for cid in ["bitcoin", "ethereum", "solana", "pax-gold", "kinesis-silver"]:
        time.sleep(8)
        try:
            d = json.loads(get(f"https://api.coingecko.com/api/v3/coins/{cid}/market_chart?vs_currency=usd&days=365&interval=daily"))
        except Exception as e:
            print("  skip", cid, e, file=sys.stderr)
            continue
        seen = {}
        for ms, p in d["prices"]:
            day = dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date().isoformat()
            seen[day] = round(p, 4)
        hist[cid] = sorted(seen.items())
    return coins, hist


# FRED (St. Louis Fed) public CSVs, no key. id: (name, group, unit)
FRED = {
    "SP500": ("S&P 500", "Indexes", ""), "NASDAQCOM": ("Nasdaq Composite", "Indexes", ""),
    "NASDAQ100": ("Nasdaq 100", "Indexes", ""), "DJIA": ("Dow Jones Industrial", "Indexes", ""),
    "DJTA": ("Dow Jones Transportation", "Indexes", ""), "DJUA": ("Dow Jones Utilities", "Indexes", ""),
    "NIKKEI225": ("Nikkei 225", "Indexes", ""), "DTWEXBGS": ("US dollar index (broad)", "Indexes", ""),
    "VIXCLS": ("VIX (S&P 500 volatility)", "Volatility", ""), "GVZCLS": ("Gold volatility (GVZ)", "Volatility", ""),
    "OVXCLS": ("Oil volatility (OVX)", "Volatility", ""),
    "DCOILWTICO": ("WTI crude oil", "Energy", "$/barrel"), "DCOILBRENTEU": ("Brent crude oil", "Energy", "$/barrel"),
    "DHHNGSP": ("Natural gas (Henry Hub)", "Energy", "$/MMBtu"), "PURANUSDM": ("Uranium", "Energy", "$/lb, monthly"),
    "PCOPPUSDM": ("Copper", "Metals", "$/tonne, monthly"), "PALUMUSDM": ("Aluminium", "Metals", "$/tonne, monthly"),
    "PNICKUSDM": ("Nickel", "Metals", "$/tonne, monthly"), "PZINCUSDM": ("Zinc", "Metals", "$/tonne, monthly"),
    "PLEADUSDM": ("Lead", "Metals", "$/tonne, monthly"), "PTINUSDM": ("Tin", "Metals", "$/tonne, monthly"),
    "PIORECRUSDM": ("Iron ore", "Metals", "$/tonne, monthly"),
    "PWHEAMTUSDM": ("Wheat", "Agriculture", "$/tonne, monthly"), "PMAIZMTUSDM": ("Corn", "Agriculture", "$/tonne, monthly"),
    "PCOFFOTMUSDM": ("Coffee", "Agriculture", "cents/lb, monthly"), "PSUGAISAUSDM": ("Sugar", "Agriculture", "cents/lb, monthly"),
    "PCOCOUSDM": ("Cocoa", "Agriculture", "$/tonne, monthly"),
    "DTB3": ("US 3-month bill yield", "Rates", "%"), "DGS2": ("US 2-year yield", "Rates", "%"),
    "DGS10": ("US 10-year yield", "Rates", "%"), "DGS30": ("US 30-year yield", "Rates", "%"),
    "T10Y2Y": ("US 10Y minus 2Y spread", "Rates", "%"),
}


def fred():
    out = {}
    for sid, (name, group, unit) in FRED.items():
        try:
            # FRED drops urllib connections; plain curl works.
            text = subprocess.run(["curl", "-sf", "-m", "60", "--retry", "2", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"],
                                  capture_output=True, check=True, text=True).stdout
        except Exception as e:
            print("  skip", sid, e, file=sys.stderr)
            continue
        monthly = "monthly" in unit
        cutoff = (dt.date.today() - dt.timedelta(days=(10 if monthly else 3) * 365)).isoformat()
        rows = []
        for line in text.splitlines()[1:]:
            d, _, v = line.partition(",")
            if d >= cutoff and v not in ("", "."):
                rows.append([d, round(float(v), 4)])
        if rows:
            out[sid] = {"name": name, "group": group, "unit": unit, "s": rows}
    return out


COMPANIES = {
    "AAPL": "0000320193", "MSFT": "0000789019", "NVDA": "0001045810",
    "TSLA": "0001318605", "AMZN": "0001018724", "GOOGL": "0001652044",
}


def periods(facts, tags, unit="USD"):
    """Merge all tags: single quarters and fiscal years, keyed by period end date.
    Fiscal Q4 is not filed on its own (it sits in the 10-K), so it is derived as
    full year minus the three reported quarters."""
    g = facts.get("facts", {}).get("us-gaap", {})
    q, a = {}, {}
    for tag in reversed(tags):  # earlier tags in the list win
        for v in g.get(tag, {}).get("units", {}).get(unit, []):
            if "start" not in v:
                continue
            days = (dt.date.fromisoformat(v["end"]) - dt.date.fromisoformat(v["start"])).days
            if 80 <= days <= 100:
                q[v["end"]] = v["val"]
            elif 350 <= days <= 380:
                a[v["end"]] = v["val"]
    for end, total in a.items():
        e = dt.date.fromisoformat(end)
        if end in q:
            continue
        inside = [v for k, v in q.items() if e - dt.timedelta(days=360) < dt.date.fromisoformat(k) < e]
        if len(inside) == 3:
            q[end] = round(total - sum(inside), 4) if unit != "USD" else total - sum(inside)
    return sorted(q.items())[-12:], sorted(a.items())[-6:]


def companies():
    out = {}
    for tk, cik in COMPANIES.items():
        time.sleep(0.3)
        sub = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik}.json"))
        time.sleep(0.3)
        facts = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"))
        rec = sub["filings"]["recent"]
        filings = []
        for i in range(len(rec["form"])):
            if rec["form"][i] in ("10-K", "10-Q", "8-K", "DEF 14A", "S-1", "4") and len(filings) < 40:
                acc = rec["accessionNumber"][i].replace("-", "")
                filings.append({"form": rec["form"][i], "date": rec["filingDate"][i],
                                "desc": rec["primaryDocDescription"][i],
                                "items": rec.get("items", [""] * 9999)[i],
                                "url": f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/{rec['primaryDocument'][i]}"})
        rev_tags = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"]
        rev = periods(facts, rev_tags)
        ni = periods(facts, ["NetIncomeLoss", "ProfitLoss"])
        eps = periods(facts, ["EarningsPerShareDiluted"], "USD/shares")
        addr = sub.get("addresses", {}).get("business", {})
        out[tk] = {
            "name": sub["name"], "cik": cik, "sic": sub.get("sicDescription", ""),
            "exchange": ", ".join(sub.get("exchanges", []) or []), "fy_end": sub.get("fiscalYearEnd", ""),
            "state": sub.get("stateOfIncorporation", ""),
            "hq": ", ".join(x for x in [addr.get("city"), addr.get("stateOrCountryDescription")] if x),
            "website": sub.get("website", ""),
            "rev_q": rev[0], "rev_a": rev[1], "ni_q": ni[0], "ni_a": ni[1], "eps_q": eps[0],
            "cash": (lambda v: v[-1] if v else None)(sorted(
                (x["end"], x["val"]) for x in facts["facts"]["us-gaap"].get("CashAndCashEquivalentsAtCarryingValue", {}).get("units", {}).get("USD", []))),
            "filings": filings,
        }
        print("  sec", tk, len(out[tk]["rev_q"]), "quarters", file=sys.stderr)
    return out


CACHE = os.path.join(HERE, "cache")


def section(name, fn):
    """Run one fetch; on failure fall back to the last good copy in cache/."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name + ".json")
    print(name, file=sys.stderr)
    try:
        val = {"at": dt.datetime.now(SOFIA).isoformat(timespec="minutes"), "v": fn()}
        json.dump(val, open(path, "w"))
    except Exception as e:
        print("  FAILED", name, e, "- using cache", file=sys.stderr)
        val = json.load(open(path)) if os.path.exists(path) else {"at": None, "v": None}
    return val


def main():
    data = {"built": dt.datetime.now(SOFIA).isoformat(timespec="minutes"), "at": {}}
    for name, fn in [("calendar", calendar), ("fx", ecb), ("fred", fred), ("crypto", crypto), ("companies", companies)]:
        r = section(name, fn)
        data["at"][name] = r["at"]
        if name == "crypto":
            data["coins"], data["coin_hist"] = r["v"] or ([], {})
        else:
            data[name] = r["v"]
    with open(OUT, "w") as f:
        f.write("window.OWL=" + json.dumps(data, separators=(",", ":")) + ";\n")
    print("wrote", OUT, os.path.getsize(OUT), "bytes", file=sys.stderr)


if __name__ == "__main__":
    main()
