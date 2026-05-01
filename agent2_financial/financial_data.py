# financial_data.py
# Three-source financial data layer — all free, no credit card
# Alpha Vantage + Finnhub + SEC EDGAR

import requests
import json
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

ALPHA_KEY   = os.getenv("ALPHA_VANTAGE_KEY", "demo")
FINNHUB_KEY = os.getenv("FINNHUB_KEY", "")
SEC_AGENT   = "amar-nemoclaw-demo@gmail.com"  # SEC requires User-Agent


# ════════════════════════════════════════════════════════
# SOURCE 1 — Alpha Vantage (free: 25 calls/day)
# ════════════════════════════════════════════════════════

def _alpha(function: str, symbol: str, **kwargs) -> dict:
    r = requests.get(
        "https://www.alphavantage.co/query",
        params={"function": function, "symbol": symbol,
                "apikey": ALPHA_KEY, **kwargs}
    )
    return r.json()


def get_stock_price(ticker: str) -> dict:
    data = _alpha("GLOBAL_QUOTE", ticker).get("Global Quote", {})
    return {
        "ticker":             ticker,
        "price":              data.get("05. price"),
        "change_pct":         data.get("10. change percent"),
        "volume":             data.get("06. volume"),
        "latest_trading_day": data.get("07. latest trading day")
    }


def get_earnings_history(ticker: str) -> list:
    quarterly = _alpha("EARNINGS", ticker).get("quarterlyEarnings", [])
    return [
        {
            "quarter":      q["fiscalDateEnding"],
            "eps_actual":   q["reportedEPS"],
            "eps_estimate": q["estimatedEPS"],
            "surprise_pct": q["surprisePercentage"]
        }
        for q in quarterly[:4]
    ]


def get_income_statement(ticker: str) -> list:
    reports = _alpha("INCOME_STATEMENT", ticker).get("quarterlyReports", [])
    return [
        {
            "quarter":          rep["fiscalDateEnding"],
            "revenue":          rep["totalRevenue"],
            "gross_profit":     rep["grossProfit"],
            "net_income":       rep["netIncome"],
            "operating_income": rep["operatingIncome"],
            "ebitda":           rep["ebitda"]
        }
        for rep in reports[:4]
    ]


# ════════════════════════════════════════════════════════
# SOURCE 2 — Finnhub (free: 60 calls/min)
# ════════════════════════════════════════════════════════

def _finnhub(endpoint: str, **params) -> dict:
    r = requests.get(
        f"https://finnhub.io/api/v1/{endpoint}",
        params={"token": FINNHUB_KEY, **params}
    )
    return r.json()


def get_analyst_rating(ticker: str) -> dict:
    data = _finnhub("stock/recommendation", symbol=ticker)
    if data:
        latest = data[0]
        return {
            "period":      latest["period"],
            "strong_buy":  latest["strongBuy"],
            "buy":         latest["buy"],
            "hold":        latest["hold"],
            "sell":        latest["sell"],
            "strong_sell": latest["strongSell"]
        }
    return {}


def get_company_news(ticker: str, days_back: int = 7) -> list:
    from datetime import timedelta
    today     = datetime.now().strftime("%Y-%m-%d")
    from_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    news = _finnhub("company-news", symbol=ticker,
                    **{"from": from_date, "to": today})
    return [
        {"headline": n["headline"], "source": n["source"], "url": n["url"]}
        for n in (news or [])[:5]
    ]


def get_key_metrics(ticker: str) -> dict:
    m = _finnhub("stock/metric", symbol=ticker, metric="all").get("metric", {})
    return {
        "pe_ratio":           m.get("peNormalizedAnnual"),
        "52w_high":           m.get("52WeekHigh"),
        "52w_low":            m.get("52WeekLow"),
        "market_cap_m":       m.get("marketCapitalization"),
        "beta":               m.get("beta"),
        "revenue_growth_yoy": m.get("revenueGrowthTTMYoy"),
        "net_margin":         m.get("netMarginTTM"),
        "roe":                m.get("roeTTM")
    }


# ════════════════════════════════════════════════════════
# SOURCE 3 — SEC EDGAR (free: unlimited, no key)
# ════════════════════════════════════════════════════════

def get_sec_filing_link(ticker: str) -> dict:
    """Return SEC EDGAR link for latest 10-Q/10-K filings."""
    return {
        "filings_url": (
            f"https://www.sec.gov/cgi-bin/browse-edgar"
            f"?action=getcompany&CIK={ticker}"
            f"&type=10-Q&dateb=&owner=include&count=4"
        ),
        "note": "Official SEC filings — income statement, balance sheet, cash flows"
    }


# ════════════════════════════════════════════════════════
# MASTER FUNCTION
# ════════════════════════════════════════════════════════

def full_research_pack(ticker: str) -> dict:
    """Pull complete data for one ticker from all three sources."""
    print(f"\n📊 Pulling data for {ticker}...")
    pack = {
        "ticker":           ticker,
        "timestamp":        datetime.now().isoformat(),
        "price":            get_stock_price(ticker),
        "earnings_history": get_earnings_history(ticker),
        "income_statement": get_income_statement(ticker),
        "analyst_rating":   get_analyst_rating(ticker),
        "recent_news":      get_company_news(ticker),
        "key_metrics":      get_key_metrics(ticker),
        "sec_filings":      get_sec_filing_link(ticker)
    }
    print(f"  ✅ Price & earnings     (Alpha Vantage)")
    print(f"  ✅ Analyst ratings      (Finnhub)")
    print(f"  ✅ Recent news          (Finnhub)")
    print(f"  ✅ Key metrics          (Finnhub)")
    print(f"  ✅ SEC filing links     (EDGAR)")
    return pack


if __name__ == "__main__":
    tickers  = ["NVDA", "AMD", "INTC"]
    all_data = {t: full_research_pack(t) for t in tickers}
    with open("sample_output/market_data.json", "w") as f:
        json.dump(all_data, f, indent=2)
    print("\n✅ market_data.json ready for NemoClaw agent")
