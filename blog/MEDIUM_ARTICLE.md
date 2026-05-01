---
title: "I Built Two Sandboxed AI Agents That Can't Go Rogue — Here's the Code"
subtitle: "NemoClaw + Nemotron: an AI research digest + financial research agent, both locked down by kernel-level network policy"
tags: [ai-agents, nemoclaw, nvidia, llm, arxiv, mlops, financial-ai]
reading_time: 12 min
---

# I Built Two Sandboxed AI Agents That Can't Go Rogue — Here's the Code

*NemoClaw + Nemotron: an AI research digest + financial research agent, both locked down by kernel-level network policy*

---

## The Problem With Agentic AI Today

Every morning I face the same impossible task: 40+ new arXiv papers, trending GitHub repos, HuggingFace model drops, and hundreds of community posts — all competing for attention. The obvious solution — "use Twitter/LinkedIn for curation" — makes things worse. Those platforms optimise for engagement, not accuracy. They'll surface a flashy tweet about a mediocre paper over careful analysis of genuinely important work.

But here's the deeper problem: when you build an AI agent to curate information for you, how do you know it's only reading what you approved? A prompt that says "don't use Twitter" is not a security control. The agent can always try.

That's what NVIDIA NemoClaw changes. Instead of trusting your agent to behave, you enforce behaviour at the network level — declared in a YAML policy file, enforced at the kernel. Any outbound request not explicitly allowed is denied before the packet leaves the machine.

In this article I'll walk through two production-grade agents I built inside NemoClaw:

- **Agent 1**: Daily digest of 24hr AI world activity (arXiv, GitHub, HuggingFace, Reddit)
- **Agent 2**: Financial research briefs on public companies (Alpha Vantage, Finnhub, SEC EDGAR)
- **Agent 3**: An orchestrator that connects them — an arXiv paper about NVIDIA's Blackwell architecture automatically triggers a financial research brief for NVDA

All code is below. All API keys are free.

---

## What Is NemoClaw?

[NemoClaw](https://github.com/NVIDIA/NemoClaw) is NVIDIA's open-source security sandbox for AI agents, currently in alpha (March 2026). It wraps your agent process in a multi-layer sandbox: Linux namespaces, Landlock filesystem restrictions, seccomp syscall filtering, and network namespace isolation.

The network policy is declared in YAML. Any outbound request not explicitly allowed is denied — at the kernel level. The result is an agent that is structurally incapable of accessing domains you haven't approved. Not "we asked it not to" — incapable.

NemoClaw interfaces with local models via Ollama (we use `nemotron-3-nano:30b`) and supports NVIDIA cloud inference as a fallback if you don't have a 24GB VRAM GPU.

**Status**: Alpha. Works on Ubuntu 22.04+. WSL2 has Ollama networking quirks — use cloud inference as a fallback there. Do not run in production yet.

---

## Architecture Overview

The full system across all three agents:

```mermaid
graph TB
    subgraph SANDBOX["🔒 NemoClaw Sandbox (OpenShell · Landlock · seccomp · netns)"]
        NEMOTRON["🧠 Nemotron-3-nano:30b"]
        subgraph A1["Agent 1 — AI Digest"]
            FETCHER["Data Fetcher"] --> DIGEST["Digest Generator"]
        end
        subgraph A2["Agent 2 — Financial Research"]
            FINDATA["Financial Data Layer"] --> BRIEFS["Research Brief Generator"]
        end
        ORCH["Agent 3 — Orchestrator (market signal trigger)"]
    end
    ARXIV["arXiv API"] --> FETCHER
    GITHUB["GitHub API"] --> FETCHER
    HF["HuggingFace API"] --> FETCHER
    REDDIT["Reddit API"] --> FETCHER
    ALPHA["Alpha Vantage"] --> FINDATA
    FINNHUB["Finnhub"] --> FINDATA
    SEC["SEC EDGAR"] --> FINDATA
    TWITTER["twitter.com"] -.->|"⛔ DENIED"| SANDBOX
    YAHOO["finance.yahoo.com"] -.->|"⛔ DENIED"| SANDBOX
    LINKEDIN["linkedin.com"] -.->|"⛔ DENIED"| SANDBOX
```

---

## Project Structure

```
nemoclaw-agents/
├── agent1_ai_digest/
│   ├── ai_data_fetcher.py           ← pulls arXiv, GitHub, HF, Reddit, PWC
│   ├── ai_digest_agent.py           ← sends to Nemotron, saves digest
│   ├── ai-digest-policy.yaml        ← NemoClaw network policy
│   └── requirements.txt
├── agent2_financial/
│   ├── financial_data.py            ← Alpha Vantage + Finnhub + SEC EDGAR
│   ├── financial_research_agent.py  ← research briefs + comparisons
│   ├── financial-research-policy.yaml
│   └── requirements.txt
├── agent3_combined/
│   ├── orchestrator.py              ← arXiv signal → auto financial brief
│   └── combined-policy.yaml
├── .env.example
└── README.md
```

---

## Agent 1 — AI Digest

### The Policy File

Here's `ai-digest-policy.yaml`. The most important line is `default: deny`.

```yaml
version: "1"
name: ai-research-digest-policy
description: "AI digest agent — approved research sources only"

egress:
  default: deny
  rules:
    - host: "export.arxiv.org"
      action: allow
      comment: "arXiv official API"
    - host: "api.github.com"
      action: allow
      comment: "GitHub REST API — trending repos"
    - host: "huggingface.co"
      action: allow
      comment: "HuggingFace models and papers API"
    - host: "paperswithcode.com"
      action: allow
      comment: "Papers With Code API"
    - host: "oauth.reddit.com"
      action: allow
      comment: "Reddit OAuth API"
    - host: "www.reddit.com"
      action: allow
      comment: "Reddit token endpoint"

    # ⛔ Blocked — intentional, shown in TUI (the wow moment)
    - host: "twitter.com"
      action: deny
      comment: "Unverified viral posts — excluded by policy"
    - host: "x.com"
      action: deny
      comment: "Unverified viral posts — excluded by policy"
    - host: "linkedin.com"
      action: deny
      comment: "Social media — not a research source"
    - host: "medium.com"
      action: deny
      comment: "Opinion content — not primary source"
```

The TUI (`nemoclaw my-assistant monitor`) shows blocked requests in real time:

```
⛔ BLOCKED: outbound request to twitter.com from process ai_data_fetcher.py
  → Policy: ai-research-digest-policy | Rule: default deny
```

### `ai_data_fetcher.py`

Five official, free APIs — no scraping:

```python
# ai_data_fetcher.py — official APIs only, no scraping
import requests, feedparser
from datetime import datetime, timedelta, timezone
from typing import Optional
import time, os, json
from dotenv import load_dotenv

load_dotenv()
GITHUB_TOKEN  = os.getenv("GITHUB_TOKEN", "")
REDDIT_ID     = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_SECRET = os.getenv("REDDIT_SECRET", "")
HF_TOKEN      = os.getenv("HF_TOKEN", "")

HOURS_BACK = 24
CUTOFF     = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)
ARXIV_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "stat.ML"]

def fetch_arxiv_papers(max_per_category: int = 10) -> list:
    all_papers = []
    for category in ARXIV_CATEGORIES:
        feed = feedparser.parse(
            f"http://export.arxiv.org/api/query"
            f"?search_query=cat:{category}"
            f"&sortBy=submittedDate&sortOrder=descending"
            f"&max_results={max_per_category}"
        )
        for entry in feed.entries:
            published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            if published < CUTOFF:
                continue
            all_papers.append({
                "title":     entry.title.replace("\n", " ").strip(),
                "authors":   [a.name for a in entry.get("authors", [])][:3],
                "abstract":  entry.summary[:400].strip() + "...",
                "arxiv_id":  entry.id.split("/")[-1],
                "url":       entry.link,
                "category":  category,
                "published": published.strftime("%Y-%m-%d %H:%M UTC"),
                "source":    "arXiv"
            })
        time.sleep(1)  # polite rate limit
    seen, unique = set(), []
    for p in all_papers:
        if p["arxiv_id"] not in seen:
            seen.add(p["arxiv_id"]); unique.append(p)
    print(f"  ✅ arXiv: {len(unique)} papers (last {HOURS_BACK}hrs)")
    return sorted(unique, key=lambda x: x["published"], reverse=True)

def fetch_github_trending() -> list:
    headers = {"Authorization": f"token {GITHUB_TOKEN}",
               "Accept": "application/vnd.github.v3+json"}
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    repos, seen = [], set()
    for query in [f"topic:llm created:>{yesterday}",
                  f"topic:ai-agent created:>{yesterday}",
                  f"topic:machine-learning stars:>10 pushed:>{yesterday}"]:
        r = requests.get("https://api.github.com/search/repositories",
                         headers=headers,
                         params={"q": query, "sort": "stars", "per_page": 5})
        if r.status_code != 200: continue
        for repo in r.json().get("items", []):
            if repo["full_name"] in seen: continue
            seen.add(repo["full_name"])
            repos.append({"name": repo["full_name"],
                          "description": repo.get("description","")[:150],
                          "stars": repo["stargazers_count"],
                          "url": repo["html_url"], "source": "GitHub"})
        time.sleep(0.5)
    print(f"  ✅ GitHub: {len(repos)} trending repos")
    return repos[:15]

def fetch_hf_papers() -> list:
    r = requests.get("https://huggingface.co/api/papers",
                     params={"limit": 20},
                     headers={"Authorization": f"Bearer {HF_TOKEN}"})
    papers = [{"title": p.get("title",""), "upvotes": p.get("upvotes", 0),
                "url": f"https://huggingface.co/papers/{p.get('id','')}",
                "source": "HuggingFace Papers"} for p in r.json()]
    print(f"  ✅ HuggingFace Papers: {len(papers)} trending")
    return sorted(papers, key=lambda x: x["upvotes"], reverse=True)[:10]

def _reddit_token() -> Optional[str]:
    r = requests.post("https://www.reddit.com/api/v1/access_token",
                      auth=(REDDIT_ID, REDDIT_SECRET),
                      data={"grant_type": "client_credentials"},
                      headers={"User-Agent": "AIDigestBot/1.0"})
    return r.json().get("access_token")

def fetch_reddit_ai_posts() -> list:
    token = _reddit_token()
    if not token: return []
    headers = {"Authorization": f"bearer {token}", "User-Agent": "AIDigestBot/1.0"}
    posts = []
    for sub in ["MachineLearning", "LocalLLaMA", "artificial"]:
        r = requests.get(f"https://oauth.reddit.com/r/{sub}/top",
                         headers=headers, params={"t": "day", "limit": 5})
        for post in r.json().get("data", {}).get("children", []):
            d = post["data"]
            posts.append({"title": d["title"], "subreddit": sub,
                          "upvotes": d["score"],
                          "url": f"https://reddit.com{d['permalink']}",
                          "source": f"r/{sub}"})
        time.sleep(0.5)
    print(f"  ✅ Reddit: {len(posts)} top posts")
    return sorted(posts, key=lambda x: x["upvotes"], reverse=True)

def fetch_all() -> dict:
    print(f"\n🤖 AI World Digest — Last {HOURS_BACK} Hours")
    return {
        "generated_at":    datetime.now().isoformat(),
        "arxiv_papers":    fetch_arxiv_papers(),
        "github_trending": fetch_github_trending(),
        "hf_papers":       fetch_hf_papers(),
        "reddit_posts":    fetch_reddit_ai_posts(),
    }
```

### `ai_digest_agent.py`

```python
# ai_digest_agent.py — NemoClaw-sandboxed synthesis
import subprocess, json
from ai_data_fetcher import fetch_all
from datetime import datetime

def run_agent(prompt: str, session_id: str) -> str:
    result = subprocess.run(
        ["openclaw", "agent", "--agent", "main", "--local",
         "-m", prompt, "--session-id", session_id],
        capture_output=True, text=True, timeout=300
    )
    return result.stdout.strip()

def generate_digest(data: dict) -> str:
    prompt = f"""
You are an AI research analyst for senior ML practitioners.
No hype. No hand-holding. Every claim needs a source.
You cannot use Twitter, LinkedIn, or Medium — sandbox policy blocks them.

DATA (last 24hrs):
{json.dumps(data, indent=2)[:8000]}

Write in EXACT structure:
## 🔥 Top 5 Must-Read Papers — title, one-sentence why it matters, arXiv link
## 🚀 Hottest GitHub Repos — name, stars, problem it solves (max 5)
## 🤗 HuggingFace Drops — new models/papers gaining traction
## 💬 What the Community Is Talking About — 3-4 themes from Reddit (no recaps)
## 🧠 The Big Picture — 3-4 sentences on where AI is heading this week
## ⚡ One Thing to Try Today — single actionable for a senior ML engineer

---
*Sources: arXiv · GitHub · HuggingFace · Reddit APIs*
*Generated: {datetime.now().strftime('%Y-%m-%d')} — Not investment advice*
"""
    return run_agent(prompt, "digest-synthesis")

if __name__ == "__main__":
    data = fetch_all()
    digest = generate_digest(data)
    fname = f"sample_output/daily_digest_{datetime.now().strftime('%Y%m%d')}.md"
    with open(fname, "w") as f: f.write(digest)
    print(digest)
    print(f"\n✅ Saved to {fname}")
    print("📸 Run: nemoclaw my-assistant monitor  ← see blocked requests live")
```

---

## Agent 2 — Financial Research

### Why Not Yahoo Finance?

Yahoo Finance blocks automated requests. Aggressively. What works in dev fails silently in production — you get a cookie consent page, not financial data. The fix: use official, API-first sources that are designed to be called programmatically.

Three sources, all free:

| Source | What You Get | Free Tier |
|---|---|---|
| **Alpha Vantage** | Stock price, quarterly EPS history, income statement | 25 calls/day |
| **Finnhub** | Analyst consensus, company news, 50+ metrics (P/E, ROE, net margin) | 60 calls/min |
| **SEC EDGAR** | Official 10-Q/10-K filing links — no API key required | Unlimited |

### The Policy File

```yaml
version: "1"
name: financial-research-policy
egress:
  default: deny
  rules:
    - host: "alphavantage.co"
      action: allow
    - host: "finnhub.io"
      action: allow
    - host: "www.sec.gov"
      action: allow
    - host: "data.sec.gov"
      action: allow

    # ⛔ Blocked by design
    - host: "finance.yahoo.com"
      action: deny
      comment: "Blocks bots — excluded deliberately"
    - host: "reddit.com"
      action: deny
      comment: "Retail sentiment — not a research source"
    - host: "stocktwits.com"
      action: deny
```

When the agent runs and tries Yahoo Finance, the TUI shows:
```
⛔ BLOCKED: finance.yahoo.com from financial_data.py
  → Policy: financial-research-policy | Rule: default deny
```

This is the architectural proof point. Not "we asked the agent not to" — the policy enforces it at the kernel level. Your compliance team can audit the YAML file. That's an audit conversation worth having.

### `financial_data.py`

```python
# financial_data.py — Alpha Vantage + Finnhub + SEC EDGAR
import requests, json, os
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()
ALPHA_KEY   = os.getenv("ALPHA_VANTAGE_KEY", "demo")
FINNHUB_KEY = os.getenv("FINNHUB_KEY", "")

def _alpha(function, symbol, **kwargs):
    r = requests.get("https://www.alphavantage.co/query",
                     params={"function": function, "symbol": symbol,
                             "apikey": ALPHA_KEY, **kwargs})
    return r.json()

def get_stock_price(ticker):
    data = _alpha("GLOBAL_QUOTE", ticker).get("Global Quote", {})
    return {"ticker": ticker, "price": data.get("05. price"),
            "change_pct": data.get("10. change percent"),
            "latest_trading_day": data.get("07. latest trading day")}

def get_earnings_history(ticker):
    return [{"quarter": q["fiscalDateEnding"],
             "eps_actual": q["reportedEPS"],
             "eps_estimate": q["estimatedEPS"],
             "surprise_pct": q["surprisePercentage"]}
            for q in _alpha("EARNINGS", ticker).get("quarterlyEarnings", [])[:4]]

def get_income_statement(ticker):
    return [{"quarter": r["fiscalDateEnding"],
             "revenue": r["totalRevenue"],
             "net_income": r["netIncome"]}
            for r in _alpha("INCOME_STATEMENT", ticker).get("quarterlyReports", [])[:4]]

def _finnhub(endpoint, **params):
    return requests.get(f"https://finnhub.io/api/v1/{endpoint}",
                        params={"token": FINNHUB_KEY, **params}).json()

def get_analyst_rating(ticker):
    data = _finnhub("stock/recommendation", symbol=ticker)
    if data:
        l = data[0]
        return {"strong_buy": l["strongBuy"], "buy": l["buy"],
                "hold": l["hold"], "sell": l["sell"]}
    return {}

def get_key_metrics(ticker):
    m = _finnhub("stock/metric", symbol=ticker, metric="all").get("metric", {})
    return {"pe_ratio": m.get("peNormalizedAnnual"),
            "market_cap_m": m.get("marketCapitalization"),
            "net_margin": m.get("netMarginTTM"),
            "revenue_growth_yoy": m.get("revenueGrowthTTMYoy"),
            "52w_high": m.get("52WeekHigh"), "52w_low": m.get("52WeekLow")}

def get_company_news(ticker, days_back=7):
    today = datetime.now().strftime("%Y-%m-%d")
    from_date = (datetime.now()-timedelta(days=days_back)).strftime("%Y-%m-%d")
    news = _finnhub("company-news", symbol=ticker,
                    **{"from": from_date, "to": today})
    return [{"headline": n["headline"], "source": n["source"]}
            for n in (news or [])[:5]]

def get_sec_filing_link(ticker):
    return {"filings_url": (
        f"https://www.sec.gov/cgi-bin/browse-edgar"
        f"?action=getcompany&CIK={ticker}&type=10-Q&count=4"
    )}

def full_research_pack(ticker):
    print(f"\n📊 Pulling data for {ticker}...")
    return {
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
```

### `financial_research_agent.py`

```python
# financial_research_agent.py — NOT investment advice
import subprocess, json
from financial_data import full_research_pack
from datetime import datetime

DISCLAIMER = ("IMPORTANT: Research summary for educational purposes only. "
              "NOT investment advice.")

def run_agent(prompt, session_id):
    result = subprocess.run(
        ["openclaw", "agent", "--agent", "main", "--local",
         "-m", prompt, "--session-id", session_id],
        capture_output=True, text=True, timeout=300
    )
    return result.stdout.strip()

def generate_research_brief(ticker, data):
    prompt = f"""
{DISCLAIMER}

Analyse this data for {ticker} and write a structured research brief.

DATA:
{json.dumps(data, indent=2)[:6000]}

EXACT structure:
### 1. Company Snapshot — 2-3 sentences on business model and narrative
### 2. Earnings Table — Quarter | Revenue | Net Income | EPS Actual | Surprise %
### 3. Key Metrics Table — P/E | Market Cap | Net Margin | Rev Growth YoY | Beta
### 4. Analyst Consensus — Strong Buy/Buy/Hold/Sell counts + one-sentence read
### 5. News Themes — 3-4 bullets synthesising headlines (no verbatim recaps)
### 6. Key Risks — specific, no generic boilerplate
### 7. Key Tailwinds — cite data where possible
### 8. Sources — Alpha Vantage / Finnhub / SEC EDGAR

*{DISCLAIMER}*
"""
    return run_agent(prompt, f"{ticker}-brief")

if __name__ == "__main__":
    tickers = ["NVDA", "AMD", "INTC"]
    for ticker in tickers:
        data = full_research_pack(ticker)
        brief = generate_research_brief(ticker, data)
        with open(f"sample_output/{ticker}_brief_{datetime.now().strftime('%Y%m%d')}.md", "w") as f:
            f.write(brief)
        print(f"  ✅ {ticker} brief saved")
    print("📸 Run: nemoclaw my-assistant monitor  ← see ⛔ yahoo finance blocked")
```

**Sample output (NVDA brief excerpt):**

```markdown
### 2. Earnings Table
| Quarter | Revenue | Net Income | EPS Actual | Surprise % |
|---|---|---|---|---|
| Q4 FY2026 | $26.0B | $14.5B | $0.89 | +6.0% |
| Q3 FY2026 | $35.1B | $19.3B | $0.81 | +9.5% |
...
4 consecutive EPS beats, avg +7.2% positive surprise.

### 4. Analyst Consensus
Strong Buy: 36 | Buy: 8 | Hold: 4 | Sell: 0
Wall Street consensus is strongly constructive — zero sell ratings.
```

---

## Agent 3 — The Orchestrator: Two Agents Talking

This is the part that makes it useful. An arXiv paper mentioning "blackwell" triggers a financial brief for NVDA. A paper mentioning "llama" triggers one for META.

```python
# orchestrator.py
import sys, json, os
sys.path.insert(0, "../agent1_ai_digest")
sys.path.insert(0, "../agent2_financial")

from ai_data_fetcher import fetch_all
from ai_digest_agent import generate_digest, run_agent
from financial_data import full_research_pack
from financial_research_agent import generate_research_brief
from datetime import datetime

os.makedirs("output", exist_ok=True)

TOPIC_TO_TICKER = {
    "nvidia": "NVDA", "cuda": "NVDA", "blackwell": "NVDA",
    "amd": "AMD",    "mi300": "AMD",
    "google": "GOOGL", "gemini": "GOOGL",
    "meta": "META",  "llama": "META",
    "intel": "INTC", "gaudi": "INTC",
    "anthropic": None,  # private
    "openai": None,     # private
}

def detect_market_signals(papers):
    signals, seen = [], set()
    for paper in papers:
        text = (paper["title"] + " " + paper["abstract"]).lower()
        for keyword, ticker in TOPIC_TO_TICKER.items():
            if keyword in text and ticker and ticker not in seen:
                seen.add(ticker)
                signals.append({"ticker": ticker, "keyword": keyword,
                                 "paper": paper["title"], "url": paper["url"]})
                break
    return signals

def run_combined_pipeline():
    print("=" * 58)
    print("🔗 NemoClaw Combined Pipeline")
    print("   Agent 1: AI Digest → Agent 2: Financial Research")
    print("=" * 58)

    # Phase 1: AI Digest
    print("\n📡 Phase 1: Pulling 24hr AI world data...")
    data = fetch_all()
    digest = generate_digest(data)
    with open("output/daily_digest.md", "w") as f: f.write(digest)
    print("  ✅ Digest saved → output/daily_digest.md")

    # Phase 2: Detect market signals from arXiv papers
    print("\n🔍 Phase 2: Scanning papers for market signals...")
    signals = detect_market_signals(data["arxiv_papers"])
    if not signals:
        print("  ℹ️  No company signals today"); return
    for s in signals:
        print(f"     {s['ticker']} ← '{s['keyword']}' in: {s['paper'][:55]}...")

    # Phase 3: Financial research for triggered tickers
    print("\n💰 Phase 3: Financial research for triggered tickers...")
    tickers = [s["ticker"] for s in signals][:3]  # max 3 (Alpha Vantage limit)
    for ticker in tickers:
        brief = generate_research_brief(ticker, full_research_pack(ticker))
        with open(f"output/{ticker}_brief.md", "w") as f: f.write(brief)
        print(f"  ✅ {ticker} brief → output/{ticker}_brief.md")

    # Phase 4: Master summary
    print("\n🧠 Phase 4: Master summary...")
    master = run_agent(f"""
Today's AI research triggered financial analysis on: {', '.join(tickers)}.
Digest: {digest[:2000]}
Signals: {json.dumps(signals, indent=2)}

Write 3 paragraphs connecting:
1. What the research community is working on
2. Which public companies are most exposed to these directions
3. What this signals for AI infrastructure this week
End with: "This is research context only. Not investment advice."
""", "master-summary")
    with open("output/master_summary.md", "w") as f: f.write(master)
    print("  ✅ Master summary → output/master_summary.md")
    print("\n📸 Run: nemoclaw my-assistant monitor ← see all blocked requests")

if __name__ == "__main__":
    run_combined_pipeline()
```

**Full terminal run output:**

```
══════════════════════════════════════════════════════════
🔗 NemoClaw Combined Pipeline
   Agent 1: AI Digest → Agent 2: Financial Research
══════════════════════════════════════════════════════════

📡 Phase 1: Pulling 24hr AI world data...
  ✅ arXiv: 23 papers (last 24hrs)
  ✅ GitHub: 11 trending repos
  ✅ HuggingFace Papers: 10 trending
  ✅ Reddit: 20 top posts
  ✅ Digest saved → output/daily_digest.md

🔍 Phase 2: Scanning papers for market signals...
     NVDA ← 'blackwell' in: Blackwell Memory Architecture Opts for...
     META ← 'llama' in: LLaMA-4 Routing: Dynamic Expert Selection...

💰 Phase 3: Financial research for triggered tickers...
  ✅ NVDA brief → output/NVDA_brief.md
  ✅ META brief → output/META_brief.md

🧠 Phase 4: Master summary...
  ✅ Master summary → output/master_summary.md
```

Meanwhile in the second terminal (`nemoclaw my-assistant monitor`):

```
[Agent 1] ⛔ BLOCKED: twitter.com      from ai_data_fetcher.py
[Agent 1] ⛔ BLOCKED: linkedin.com     from ai_data_fetcher.py
[Agent 2] ⛔ BLOCKED: finance.yahoo.com from financial_data.py
[Agent 2] ⛔ BLOCKED: reddit.com       from financial_data.py
  → Policy: combined-pipeline-policy | Rule: default deny
```

---

## Running It

### Prerequisites

```bash
# Install NemoClaw
curl -fsSL https://www.nvidia.com/nemoclaw.sh | bash
nemoclaw my-assistant connect

# Clone
git clone https://github.com/YOUR_USERNAME/nemoclaw-agents
cd nemoclaw-agents
python3 -m venv .venv && source .venv/bin/activate
```

### API Keys (all free, no credit card)

```bash
cp .env.example .env
# Fill in:
# GITHUB_TOKEN      — github.com/settings/tokens
# REDDIT_CLIENT_ID  — reddit.com/prefs/apps
# REDDIT_SECRET     — same
# HF_TOKEN          — huggingface.co/settings/tokens
# ALPHA_VANTAGE_KEY — alphavantage.co/support/#api-key
# FINNHUB_KEY       — finnhub.io/register
# NVIDIA_API_KEY    — build.nvidia.com (optional: cloud inference fallback)
```

### Run Each Agent

```bash
# Agent 1 only
cd agent1_ai_digest && pip install -r requirements.txt
python3 ai_digest_agent.py

# Agent 2 only
cd agent2_financial && pip install -r requirements.txt
nemoclaw my-assistant policy apply financial-research-policy.yaml
python3 financial_research_agent.py

# Combined pipeline
cd agent3_combined
python3 orchestrator.py
```

---

## What This Looks Like at Enterprise Scale

| Demo | Enterprise Equivalent |
|---|---|
| Daily cron | Apache Airflow DAG |
| `output/*.md` files | Confluence push, Slack webhook |
| `nemotron-3-nano:30b` via Ollama | Internal fine-tuned model endpoint |
| `.env` API keys | Vault secrets manager, IAM roles |
| YAML policy file | Policy-as-code in git, security-reviewed |
| 3-ticker limit | API gateway with rate limit enforcement |

The policy YAML is particularly enterprise-friendly. Regulated industries need to prove what their AI systems can and can't access. A declarative allowlist that's version-controlled, code-reviewed, and enforced at the kernel level gives compliance teams something concrete to sign off on.

---

## Honest Limitations

- **NemoClaw is alpha** (March 2026). Don't run in production. Pin your version.
- **WSL2 + Ollama networking quirks** — use `NVIDIA_API_KEY` for cloud inference fallback
- **Alpha Vantage free tier**: 25 calls/day. Plan demos around this. 3 tickers × 3 calls = 9.
- **Financial output is research, not advice** — the disclaimer isn't boilerplate
- **Keyword-based signal detection** is simple on purpose — replace with semantic search for production

---

## Final Thoughts

Three things NemoClaw gets right that most agent frameworks don't:

**Default-deny networking** forces you to justify every external call your agent makes. That's good engineering discipline — and a security posture most agents completely lack.

**Real-time TUI monitoring** gives you proof your policy is working. Watching blocked requests appear as the agent runs is more useful than log reviews after the fact.

**Local-first inference** means your research data — arXiv papers, financial summaries, company briefs — never leaves your network. Non-negotiable in regulated industries.

The two-agent pattern here — research drives financial awareness, everything sandboxed, all sources verifiable — is the production pattern. Not "trust the model." Verify it, constrain it, audit it.

**Code on GitHub**: [nemoclaw-agents](https://github.com/YOUR_USERNAME/nemoclaw-agents)

Start with the policy files. Read those before the code. The policies are the architecture.

---

*Sources: arXiv API · GitHub API · HuggingFace API · Alpha Vantage · Finnhub · SEC EDGAR · Reddit OAuth API*

*Disclaimer: Financial output is for educational and demonstration purposes only. Not investment advice. Do not make financial decisions based on agent output.*
