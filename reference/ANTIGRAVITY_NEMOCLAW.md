# NemoClaw Blog Series — Google Antigravity Vibe Coding Instructions

> **Model**: Claude Sonnet 4.6  
> **Platform**: Google Antigravity (AgentKit 2.0)  
> **Project**: NemoClaw Two-Agent Blog Series — AI Digest + Financial Research  
> **Author**: Amar  
> **Output**: Working code + Medium blog (3 parts) + Screenshots + Mermaid diagrams + README  

---

## 🧭 Mission Overview

Build a complete, publishable blog series demonstrating two production-grade AI research
agents running inside NVIDIA NemoClaw's security sandbox. Each agent is fully functional,
the blog is ready to copy-paste to Medium, and every diagram and screenshot is generated
by the agent itself.

**Do not ask for clarification. Execute all missions sequentially.**  
**Use Claude Sonnet 4.6 for all code generation and blog writing tasks.**

---

## 📁 Project Structure to Create

```
nemoclaw-agents/
├── .agent/
│   └── skills/
│       └── nemoclaw-blog.md          ← this file (self-referential skill)
├── agent1_ai_digest/
│   ├── ai_data_fetcher.py
│   ├── ai_digest_agent.py
│   ├── ai-digest-policy.yaml
│   ├── requirements.txt
│   └── sample_output/
│       └── daily_digest_sample.md
├── agent2_financial/
│   ├── financial_data.py
│   ├── financial_research_agent.py
│   ├── financial-research-policy.yaml
│   ├── requirements.txt
│   └── sample_output/
│       └── nvda_research_brief_sample.md
├── agent3_combined/
│   ├── orchestrator.py
│   ├── combined-policy.yaml
│   └── requirements.txt
├── blog/
│   ├── part1_ai_digest.md
│   ├── part2_financial_research.md
│   └── part3_combined_pipeline.md
├── diagrams/
│   ├── architecture_overview.mmd
│   ├── agent1_flow.mmd
│   ├── agent2_flow.mmd
│   └── combined_pipeline.mmd
├── screenshots/
│   └── .gitkeep                      ← browser agent fills this
├── README.md
└── implementation_plan.md
```

---

## ⚙️ Antigravity Agent Configuration

```yaml
# .antigravity/config.yaml
model: claude-sonnet-4-6
review_policy: manual                  # ask before running pip install
terminal_execution: auto               # auto-run git, mkdir, touch
browser_agent: enabled                 # for screenshot capture
artifact_generation: enabled           # task lists, plans, screenshots
```

---

## 🚀 Mission 1 — Project Scaffold

**Instruction to Antigravity agent:**

```
Create the full project directory structure for nemoclaw-agents/ as defined
in the Project Structure section above. Initialize a git repo, create a 
virtual environment, and produce an implementation_plan.md artifact that 
lists every file to be created with a one-line description of its purpose.

Use the terminal to:
  mkdir -p nemoclaw-agents/{.agent/skills,agent1_ai_digest/sample_output,
    agent2_financial/sample_output,agent3_combined,blog,diagrams,screenshots}
  cd nemoclaw-agents && git init
  python -m venv .venv && source .venv/bin/activate
  touch README.md implementation_plan.md
```

**Expected artifact**: `implementation_plan.md` listing all 20+ files.

---

## 🚀 Mission 2 — Agent 1: AI Digest (Full Code)

**Instruction to Antigravity agent:**

```
Using Claude Sonnet 4.6, write the complete production-ready code for 
Agent 1 (AI Digest). Write all files below exactly as specified.
Do not truncate. Do not use placeholders.
```

### File: `agent1_ai_digest/requirements.txt`

```
feedparser==6.0.11
requests==2.31.0
python-dotenv==1.0.0
```

### File: `agent1_ai_digest/ai-digest-policy.yaml`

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
    - host: "arxiv.org"
      action: allow
      comment: "arXiv paper links"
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
      comment: "Reddit OAuth API — r/MachineLearning, r/LocalLLaMA"
    - host: "www.reddit.com"
      action: allow
      comment: "Reddit token endpoint"

    # ⛔ Blocked — intentional, shown in TUI (blog wow moment)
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

### File: `agent1_ai_digest/ai_data_fetcher.py`

```python
# ai_data_fetcher.py
# Pulls last 24 hours of AI world activity from official APIs
# Sources: arXiv · GitHub · HuggingFace · Papers With Code · Reddit
# No scraping — all official/free APIs

import requests
import feedparser
from datetime import datetime, timedelta, timezone
from typing import Optional
import time
import os
from dotenv import load_dotenv

load_dotenv()

# ── Config ───────────────────────────────────────────────
GITHUB_TOKEN  = os.getenv("GITHUB_TOKEN", "")
REDDIT_ID     = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_SECRET = os.getenv("REDDIT_SECRET", "")
HF_TOKEN      = os.getenv("HF_TOKEN", "")

HOURS_BACK = 24
CUTOFF     = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)

ARXIV_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "stat.ML"]


# ════════════════════════════════════════════════════════
# SOURCE 1 — arXiv Official API
# ════════════════════════════════════════════════════════

def fetch_arxiv_papers(max_per_category: int = 10) -> list:
    """Pull latest papers from arXiv official Atom API."""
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
            authors = [a.name for a in entry.get("authors", [])][:3]
            all_papers.append({
                "title":     entry.title.replace("\n", " ").strip(),
                "authors":   authors,
                "abstract":  entry.summary[:400].replace("\n", " ").strip() + "...",
                "arxiv_id":  entry.id.split("/")[-1],
                "url":       entry.link,
                "category":  category,
                "published": published.strftime("%Y-%m-%d %H:%M UTC"),
                "source":    "arXiv"
            })
        time.sleep(1)

    # Deduplicate
    seen, unique = set(), []
    for p in all_papers:
        if p["arxiv_id"] not in seen:
            seen.add(p["arxiv_id"])
            unique.append(p)

    print(f"  ✅ arXiv: {len(unique)} papers (last {HOURS_BACK}hrs)")
    return sorted(unique, key=lambda x: x["published"], reverse=True)


# ════════════════════════════════════════════════════════
# SOURCE 2 — GitHub Search API
# ════════════════════════════════════════════════════════

def fetch_github_trending() -> list:
    """Today's trending AI/ML repos via GitHub Search API."""
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    queries = [
        f"topic:llm created:>{yesterday}",
        f"topic:large-language-model created:>{yesterday}",
        f"topic:ai-agent created:>{yesterday}",
        f"topic:machine-learning stars:>10 pushed:>{yesterday}",
    ]
    repos, seen = [], set()

    for query in queries:
        r = requests.get(
            "https://api.github.com/search/repositories",
            headers=headers,
            params={"q": query, "sort": "stars", "order": "desc", "per_page": 5}
        )
        if r.status_code != 200:
            continue
        for repo in r.json().get("items", []):
            if repo["full_name"] in seen:
                continue
            seen.add(repo["full_name"])
            repos.append({
                "name":        repo["full_name"],
                "description": repo.get("description", "No description")[:150],
                "stars":       repo["stargazers_count"],
                "url":         repo["html_url"],
                "language":    repo.get("language", "Unknown"),
                "topics":      repo.get("topics", [])[:5],
                "created":     repo["created_at"][:10],
                "source":      "GitHub"
            })
        time.sleep(0.5)

    print(f"  ✅ GitHub: {len(repos)} trending repos")
    return repos[:15]


# ════════════════════════════════════════════════════════
# SOURCE 3 — HuggingFace Hub API
# ════════════════════════════════════════════════════════

def fetch_huggingface_models() -> list:
    """Latest text-generation models updated in last 24hrs."""
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    r = requests.get(
        "https://huggingface.co/api/models",
        params={"sort": "lastModified", "direction": -1,
                "limit": 20, "filter": "text-generation"},
        headers=headers
    )
    models = []
    for m in r.json():
        last_mod = m.get("lastModified", "")
        if last_mod:
            mod_dt = datetime.fromisoformat(last_mod.replace("Z", "+00:00"))
            if mod_dt < CUTOFF:
                continue
        models.append({
            "model_id":      m["modelId"],
            "author":        m.get("author", "unknown"),
            "likes":         m.get("likes", 0),
            "downloads":     m.get("downloads", 0),
            "url":           f"https://huggingface.co/{m['modelId']}",
            "tags":          m.get("tags", [])[:6],
            "last_modified": last_mod[:10],
            "source":        "HuggingFace"
        })
    print(f"  ✅ HuggingFace: {len(models)} new models")
    return sorted(models, key=lambda x: x["likes"], reverse=True)


def fetch_hf_papers() -> list:
    """HuggingFace papers of the day."""
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    r = requests.get(
        "https://huggingface.co/api/papers",
        params={"limit": 20},
        headers=headers
    )
    papers = []
    for p in r.json():
        papers.append({
            "title":     p.get("title", ""),
            "upvotes":   p.get("upvotes", 0),
            "url":       f"https://huggingface.co/papers/{p.get('id', '')}",
            "published": p.get("publishedAt", "")[:10],
            "source":    "HuggingFace Papers"
        })
    print(f"  ✅ HuggingFace Papers: {len(papers)} trending")
    return sorted(papers, key=lambda x: x["upvotes"], reverse=True)[:10]


# ════════════════════════════════════════════════════════
# SOURCE 4 — Papers With Code
# ════════════════════════════════════════════════════════

def fetch_papers_with_code() -> list:
    """Latest papers with GitHub implementations."""
    r = requests.get(
        "https://paperswithcode.com/api/v1/papers/",
        params={"ordering": "-published", "items_per_page": 15}
    )
    papers = []
    for p in r.json().get("results", []):
        published = p.get("published", "")
        if published:
            pub_dt = datetime.fromisoformat(published).replace(tzinfo=timezone.utc)
            if pub_dt < CUTOFF:
                continue
        papers.append({
            "title":      p.get("title", ""),
            "abstract":   (p.get("abstract") or "")[:300] + "...",
            "url":        f"https://paperswithcode.com{p.get('url_abs', '')}",
            "github_url": p.get("url_pdf", ""),
            "stars":      p.get("stars", 0),
            "published":  published[:10],
            "source":     "Papers With Code"
        })
    print(f"  ✅ Papers With Code: {len(papers)} papers with code")
    return papers


# ════════════════════════════════════════════════════════
# SOURCE 5 — Reddit API
# ════════════════════════════════════════════════════════

def _reddit_token() -> Optional[str]:
    r = requests.post(
        "https://www.reddit.com/api/v1/access_token",
        auth=(REDDIT_ID, REDDIT_SECRET),
        data={"grant_type": "client_credentials"},
        headers={"User-Agent": "AIDigestBot/1.0"}
    )
    return r.json().get("access_token")


def fetch_reddit_ai_posts() -> list:
    """Top AI posts from key subreddits — last 24hrs."""
    token = _reddit_token()
    if not token:
        print("  ⚠️  Reddit token failed — skipping")
        return []
    headers = {
        "Authorization": f"bearer {token}",
        "User-Agent": "AIDigestBot/1.0"
    }
    subreddits = ["MachineLearning", "LocalLLaMA", "artificial", "singularity"]
    posts = []
    for sub in subreddits:
        r = requests.get(
            f"https://oauth.reddit.com/r/{sub}/top",
            headers=headers,
            params={"t": "day", "limit": 5}
        )
        for post in r.json().get("data", {}).get("children", []):
            d = post["data"]
            posts.append({
                "title":    d["title"],
                "subreddit": sub,
                "upvotes":  d["score"],
                "comments": d["num_comments"],
                "url":      f"https://reddit.com{d['permalink']}",
                "source":   f"r/{sub}"
            })
        time.sleep(0.5)
    print(f"  ✅ Reddit: {len(posts)} top posts")
    return sorted(posts, key=lambda x: x["upvotes"], reverse=True)


# ════════════════════════════════════════════════════════
# MASTER FETCH
# ════════════════════════════════════════════════════════

def fetch_all() -> dict:
    print(f"\n🤖 AI World Digest — Last {HOURS_BACK} Hours")
    print(f"⏰ Cutoff: {CUTOFF.strftime('%Y-%m-%d %H:%M UTC')}\n")
    data = {
        "generated_at":     datetime.now().isoformat(),
        "window":           f"Last {HOURS_BACK} hours",
        "arxiv_papers":     fetch_arxiv_papers(),
        "github_trending":  fetch_github_trending(),
        "hf_models":        fetch_huggingface_models(),
        "hf_papers":        fetch_hf_papers(),
        "papers_with_code": fetch_papers_with_code(),
        "reddit_posts":     fetch_reddit_ai_posts(),
    }
    print(f"\n📦 Total:")
    for k, v in data.items():
        if isinstance(v, list):
            print(f"   {k:<22}: {len(v)}")
    return data


if __name__ == "__main__":
    import json
    data = fetch_all()
    with open("ai_world_24hr.json", "w") as f:
        json.dump(data, f, indent=2)
    print("\n✅ Saved to ai_world_24hr.json")
```

### File: `agent1_ai_digest/ai_digest_agent.py`

```python
# ai_digest_agent.py
# NemoClaw-sandboxed AI digest agent
# Model: Claude Sonnet 4.6 via NVIDIA cloud inference (Nemotron)

import subprocess
import json
from ai_data_fetcher import fetch_all
from datetime import datetime


def run_agent(prompt: str, session_id: str) -> str:
    """Send prompt to NemoClaw OpenClaw agent."""
    result = subprocess.run(
        [
            "openclaw", "agent",
            "--agent", "main",
            "--local",
            "-m", prompt,
            "--session-id", session_id
        ],
        capture_output=True,
        text=True,
        timeout=300
    )
    return result.stdout.strip()


SYSTEM_CONTEXT = """
You are an AI research analyst writing a daily digest for ML engineers
and AI architects. Your audience is senior practitioners — no hand-holding,
no hype, no marketing language. Every claim needs a source.

Your digest covers:
- arXiv papers (cs.AI, cs.LG, cs.CL, cs.CV, stat.ML)
- GitHub repos trending in AI
- HuggingFace model and paper drops
- Community discussion (Reddit r/MachineLearning, r/LocalLLaMA)

You do NOT use Twitter, LinkedIn, or Medium as sources.
These are blocked by sandbox policy and you cannot reach them.
"""


def generate_digest(data: dict) -> str:
    """Feed raw data to agent for synthesis."""
    prompt = f"""
{SYSTEM_CONTEXT}

Based on the following data from the last 24 hours, write a structured
daily digest. Be sharp. Be opinionated. Cut the noise.

DATA:
{json.dumps(data, indent=2)[:8000]}

Write the digest in this EXACT structure — no deviation:

## 🔥 Top 5 Must-Read Papers (last 24hrs)
For each: paper title, one-sentence why it matters, arXiv link.
Rank by novelty and practical relevance to practitioners.

## 🚀 Hottest GitHub Repos Right Now
For each: repo name, star count, what problem it solves in one line.
Maximum 5 repos. Prioritize newly created over just updated.

## 🤗 HuggingFace Drops Worth Noting
New models or papers gaining traction. Flag any that hit >100 upvotes.

## 💬 What the Community Is Talking About
Synthesize Reddit top posts into 3-4 themes. No individual post recaps.
What is the underlying debate or excitement?

## 🧠 The Big Picture
3-4 sentences: what does today's activity signal about where AI is
heading this week? Is there a theme across papers, repos, and community?

## ⚡ One Thing to Try Today
Single actionable recommendation for a senior ML engineer.
Something they can actually run or read in under 2 hours.

---
*Sources: arXiv API · GitHub API · HuggingFace API · Reddit API*
*Generated by NemoClaw AI Digest Agent — {datetime.now().strftime('%Y-%m-%d')}*
*Disclaimer: Research digest only. Not investment or business advice.*
"""
    return run_agent(prompt, "digest-synthesis")


if __name__ == "__main__":
    # Step 1: Pull all data
    data = fetch_all()

    # Save raw data
    with open("sample_output/ai_world_24hr.json", "w") as f:
        json.dump(data, f, indent=2)

    # Step 2: Agent synthesises digest
    print("\n🧠 Agent synthesising digest...\n")
    digest = generate_digest(data)

    # Save final digest
    fname = f"sample_output/daily_digest_{datetime.now().strftime('%Y%m%d')}.md"
    with open(fname, "w") as f:
        f.write(digest)

    print(digest)
    print(f"\n✅ Saved to {fname}")
    print("📸 Open NemoClaw TUI to see blocked requests logged in real time")
    print("   Command: nemoclaw my-assistant monitor")
```

---

## 🚀 Mission 3 — Agent 2: Financial Research (Full Code)

**Instruction to Antigravity agent:**

```
Using Claude Sonnet 4.6, write the complete production-ready code for 
Agent 2 (Financial Research). Write all files below exactly as specified.
```

### File: `agent2_financial/requirements.txt`

```
requests==2.31.0
python-dotenv==1.0.0
```

### File: `agent2_financial/financial-research-policy.yaml`

```yaml
version: "1"
name: financial-research-policy
description: "Sandboxed financial research — approved data sources only"

egress:
  default: deny
  rules:
    - host: "alphavantage.co"
      action: allow
      comment: "Alpha Vantage — stock price, EPS, income statement"
    - host: "finnhub.io"
      action: allow
      comment: "Finnhub — analyst ratings, news, key metrics"
    - host: "efts.sec.gov"
      action: allow
      comment: "SEC EDGAR full-text search"
    - host: "www.sec.gov"
      action: allow
      comment: "SEC EDGAR company filings"
    - host: "data.sec.gov"
      action: allow
      comment: "SEC EDGAR structured data API"

    # ⛔ Blocked — bot-detected or unverified (blog wow moment)
    - host: "finance.yahoo.com"
      action: deny
      comment: "Blocks automated requests — excluded deliberately"
    - host: "reddit.com"
      action: deny
      comment: "Unverified retail sentiment — not a research source"
    - host: "stocktwits.com"
      action: deny
      comment: "Social media — not a primary source"
```

### File: `agent2_financial/financial_data.py`

```python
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
```

### File: `agent2_financial/financial_research_agent.py`

```python
# financial_research_agent.py
# NemoClaw-sandboxed financial research agent
# Disclaimer: research only — not investment advice

import subprocess
import json
from financial_data import full_research_pack
from datetime import datetime


def run_agent(prompt: str, session_id: str) -> str:
    result = subprocess.run(
        ["openclaw", "agent", "--agent", "main",
         "--local", "-m", prompt, "--session-id", session_id],
        capture_output=True, text=True, timeout=300
    )
    return result.stdout.strip()


DISCLAIMER = (
    "IMPORTANT: This is a financial research summary for educational purposes only. "
    "It is NOT investment advice. Do not make investment decisions based on this output."
)


def generate_research_brief(ticker: str, data: dict) -> str:
    prompt = f"""
{DISCLAIMER}

You are a financial research analyst. Analyse the data below for {ticker}
and write a structured research brief for a technical audience.

DATA:
{json.dumps(data, indent=2)[:6000]}

Write the brief in this EXACT structure:

## {ticker} — Financial Research Brief
*Generated: {datetime.now().strftime('%Y-%m-%d')} | Source: Alpha Vantage + Finnhub + SEC EDGAR*

### 1. Company Snapshot
2-3 sentences. Business model, market position, recent narrative.

### 2. Recent Earnings Performance
Table: Quarter | Revenue | Net Income | EPS Actual | EPS Est. | Surprise %
Last 4 quarters. Note beat/miss trend clearly.

### 3. Key Metrics
Table: Metric | Value | Context
Include: P/E, Market Cap, Net Margin, Revenue Growth YoY, ROE, Beta, 52W range.

### 4. Analyst Consensus
Strong Buy / Buy / Hold / Sell / Strong Sell counts.
One sentence on what the consensus signals.

### 5. Recent News Themes
3-4 bullet points. Synthesise headlines — do not list them verbatim.

### 6. Key Risks
Bullet points. Be specific. No generic "market risk" boilerplate.

### 7. Key Tailwinds
Bullet points. Cite data where possible.

### 8. Sources
- Alpha Vantage (price, EPS, income statement)
- Finnhub (analyst ratings, news, metrics)
- SEC EDGAR (official filings)

*{DISCLAIMER}*
"""
    return run_agent(prompt, f"{ticker}-brief")


def generate_comparison(tickers: list, all_data: dict) -> str:
    prompt = f"""
{DISCLAIMER}

Compare {', '.join(tickers)} head-to-head as competitors.
Use the following data:

{json.dumps(all_data, indent=2)[:8000]}

Write a comparison in this structure:

## Head-to-Head Comparison: {' vs '.join(tickers)}

### Metrics Table
| Metric            | {' | '.join(tickers)} |
|---|{'|'.join(['---'] * len(tickers))}|
Include: Revenue (latest Q), Revenue YoY growth %, Net Margin %, P/E, Market Cap, FCF

### Competitive Analysis
3 paragraphs. Who is winning on growth? Who on profitability? Who on valuation?

### Key Differentiators
Bullet points per company. What makes each one structurally different?

### Bottom Line
2 sentences synthesising the comparison. No stock recommendations.

*{DISCLAIMER}*
"""
    return run_agent(prompt, "comparison")


if __name__ == "__main__":
    tickers = ["NVDA", "AMD", "INTC"]

    # Pull data
    all_data = {t: full_research_pack(t) for t in tickers}
    with open("sample_output/market_data.json", "w") as f:
        json.dump(all_data, f, indent=2)

    # Individual briefs
    for ticker in tickers:
        print(f"\n🧠 Generating brief for {ticker}...")
        brief = generate_research_brief(ticker, all_data[ticker])
        fname = f"sample_output/{ticker}_brief_{datetime.now().strftime('%Y%m%d')}.md"
        with open(fname, "w") as f:
            f.write(brief)
        print(f"  ✅ Saved to {fname}")

    # Comparison
    print("\n🧠 Generating head-to-head comparison...")
    comparison = generate_comparison(tickers, all_data)
    with open("sample_output/comparison_NVDA_AMD_INTC.md", "w") as f:
        f.write(comparison)

    print("\n✅ All research briefs saved to sample_output/")
    print("📸 nemoclaw my-assistant monitor  ← see blocked yahoo finance in TUI")
```

---

## 🚀 Mission 4 — Agent 3: Combined Orchestrator

**Instruction to Antigravity agent:**

```
Write the combined orchestrator that runs both agents in sequence.
Trigger: a high-upvote arXiv paper about a company's technology
automatically queues a financial research brief for that company.
```

### File: `agent3_combined/orchestrator.py`

```python
# orchestrator.py
# Combined pipeline: AI Digest Agent → Financial Research Agent
# Trigger: arXiv paper about a company's tech → auto financial brief

import sys
import json
sys.path.insert(0, "../agent1_ai_digest")
sys.path.insert(0, "../agent2_financial")

from ai_data_fetcher import fetch_all
from ai_digest_agent import generate_digest, run_agent
from financial_data import full_research_pack
from financial_research_agent import generate_research_brief
from datetime import datetime

# Map research topics to tickers for auto-trigger
TOPIC_TO_TICKER = {
    "nvidia":    "NVDA",
    "cuda":      "NVDA",
    "hopper":    "NVDA",
    "blackwell": "NVDA",
    "amd":       "AMD",
    "mi300":     "AMD",
    "rdna":      "AMD",
    "intel":     "INTC",
    "gaudi":     "INTC",
    "google":    "GOOGL",
    "gemini":    "GOOGL",
    "openai":    None,   # Private
    "anthropic": None,   # Private
    "meta":      "META",
    "llama":     "META",
    "mistral":   None,   # Private
}


def detect_market_signals(papers: list) -> list:
    """
    Scan arXiv papers for company mentions.
    Returns list of (ticker, paper) tuples for auto-triggering.
    """
    signals = []
    for paper in papers:
        text = (paper["title"] + " " + paper["abstract"]).lower()
        for keyword, ticker in TOPIC_TO_TICKER.items():
            if keyword in text and ticker:
                signals.append({
                    "ticker":  ticker,
                    "keyword": keyword,
                    "paper":   paper["title"],
                    "url":     paper["url"]
                })
                break
    # Deduplicate by ticker
    seen, unique = set(), []
    for s in signals:
        if s["ticker"] not in seen:
            seen.add(s["ticker"])
            unique.append(s)
    return unique


def run_combined_pipeline():
    print("=" * 60)
    print("🔗 NemoClaw Combined Pipeline")
    print("   Agent 1: AI Digest → Agent 2: Financial Research")
    print("=" * 60)

    # ── PHASE 1: AI Digest ────────────────────────────────
    print("\n📡 Phase 1: Pulling AI world data (last 24hrs)...")
    data = fetch_all()

    with open("ai_world_raw.json", "w") as f:
        json.dump(data, f, indent=2)

    print("\n🧠 Phase 1: Generating AI digest...")
    digest = generate_digest(data)
    with open("output/daily_digest.md", "w") as f:
        f.write(digest)
    print("  ✅ AI Digest saved")

    # ── PHASE 2: Detect Market Signals ────────────────────
    print("\n🔍 Phase 2: Scanning papers for market signals...")
    signals = detect_market_signals(data["arxiv_papers"])

    if not signals:
        print("  ℹ️  No company signals in today's papers")
        return

    print(f"  📊 Found {len(signals)} signals:")
    for s in signals:
        print(f"     {s['ticker']} ← '{s['keyword']}' in: {s['paper'][:60]}...")

    # ── PHASE 3: Financial Research ───────────────────────
    print("\n💰 Phase 3: Running financial research for triggered tickers...")
    tickers    = [s["ticker"] for s in signals][:3]  # Max 3 (API rate limits)
    all_briefs = {}

    for ticker in tickers:
        print(f"\n  Researching {ticker}...")
        market_data = full_research_pack(ticker)
        brief       = generate_research_brief(ticker, market_data)
        all_briefs[ticker] = brief
        with open(f"output/{ticker}_brief.md", "w") as f:
            f.write(brief)
        print(f"  ✅ {ticker} brief saved")

    # ── PHASE 4: Master Summary ───────────────────────────
    print("\n🧠 Phase 4: Generating master summary...")
    master_prompt = f"""
    Today's AI research activity triggered financial research on: {', '.join(tickers)}.
    
    AI Digest summary:
    {digest[:2000]}
    
    Market signals detected:
    {json.dumps(signals, indent=2)}
    
    Write a 3-paragraph executive summary connecting:
    1. What the AI research community is working on today
    2. Which public companies are most exposed to these research directions  
    3. What this might mean for the AI infrastructure landscape this week
    
    Be analytical. Cite the papers. Name the companies.
    End with: "This is research context only. Not investment advice."
    """
    master = run_agent(master_prompt, "master-summary")
    with open("output/master_summary.md", "w") as f:
        f.write(master)

    print("\n" + "=" * 60)
    print("✅ Combined pipeline complete")
    print(f"   Digest:   output/daily_digest.md")
    for ticker in tickers:
        print(f"   {ticker}:     output/{ticker}_brief.md")
    print(f"   Summary:  output/master_summary.md")
    print("\n📸 nemoclaw my-assistant monitor  ← see all blocked requests in TUI")


if __name__ == "__main__":
    import os
    os.makedirs("output", exist_ok=True)
    run_combined_pipeline()
```

---

## 🚀 Mission 5 — Mermaid Diagrams

**Instruction to Antigravity agent:**

```
Write all four Mermaid diagram files to the diagrams/ directory exactly 
as specified below. Do not modify structure.
```

### File: `diagrams/architecture_overview.mmd`

```mermaid
graph TB
    subgraph SANDBOX["🔒 NemoClaw Sandbox (OpenShell · Landlock · seccomp · netns)"]
        NEMOTRON["🧠 Nemotron-3-nano:30b<br/>(via Ollama — local inference)"]

        subgraph A1["Agent 1 — AI Digest"]
            FETCHER["Data Fetcher"]
            DIGEST["Digest Generator"]
        end

        subgraph A2["Agent 2 — Financial Research"]
            FINDATA["Financial Data Layer"]
            BRIEFS["Research Brief Generator"]
        end

        ORCH["Agent 3 — Orchestrator<br/>(market signal trigger)"]
    end

    subgraph SOURCES_A1["✅ Approved Sources (Agent 1)"]
        ARXIV["arXiv API"]
        GITHUB["GitHub API"]
        HF["HuggingFace API"]
        PWC["Papers With Code"]
        REDDIT["Reddit API"]
    end

    subgraph SOURCES_A2["✅ Approved Sources (Agent 2)"]
        ALPHA["Alpha Vantage"]
        FINNHUB["Finnhub"]
        SEC["SEC EDGAR"]
    end

    subgraph BLOCKED["⛔ Blocked by Policy"]
        TWITTER["twitter.com"]
        YAHOO["finance.yahoo.com"]
        LINKEDIN["linkedin.com"]
    end

    ARXIV --> FETCHER
    GITHUB --> FETCHER
    HF --> FETCHER
    PWC --> FETCHER
    REDDIT --> FETCHER
    FETCHER --> DIGEST
    DIGEST --> NEMOTRON

    ALPHA --> FINDATA
    FINNHUB --> FINDATA
    SEC --> FINDATA
    FINDATA --> BRIEFS
    BRIEFS --> NEMOTRON

    DIGEST --> ORCH
    BRIEFS --> ORCH
    ORCH --> NEMOTRON

    TWITTER -.->|"⛔ DENIED"| SANDBOX
    YAHOO -.->|"⛔ DENIED"| SANDBOX
    LINKEDIN -.->|"⛔ DENIED"| SANDBOX

    style SANDBOX fill:#f0f4ff,stroke:#4a5ab5,stroke-width:2px,stroke-dasharray:6
    style BLOCKED fill:#fff0f0,stroke:#cc3333
    style SOURCES_A1 fill:#f0fff4,stroke:#339966
    style SOURCES_A2 fill:#fffbf0,stroke:#cc8800
```

### File: `diagrams/agent1_flow.mmd`

```mermaid
sequenceDiagram
    participant U as User / Cron
    participant O as Orchestrator
    participant F as Data Fetcher
    participant N as NemoClaw Sandbox
    participant API as Approved APIs
    participant B as ⛔ Blocked

    U->>O: Run digest (daily 7am)
    O->>N: Apply ai-digest-policy.yaml
    O->>F: fetch_all()

    F->>API: arXiv API (cs.AI, cs.LG, cs.CL)
    API-->>F: Last 24hr papers

    F->>API: GitHub Search API
    API-->>F: Trending AI repos

    F->>API: HuggingFace API
    API-->>F: New models + papers

    F->>API: Reddit OAuth API
    API-->>F: r/ML + r/LocalLLaMA top posts

    F->>B: twitter.com
    B-->>F: ⛔ BLOCKED (logged in TUI)

    F->>B: linkedin.com
    B-->>F: ⛔ BLOCKED (logged in TUI)

    F-->>O: ai_world_24hr.json

    O->>N: openclaw agent — generate_digest()
    N-->>O: Structured markdown digest

    O->>U: daily_digest_YYYYMMDD.md
```

### File: `diagrams/agent2_flow.mmd`

```mermaid
sequenceDiagram
    participant T as Trigger (manual / orchestrator)
    participant R as Research Agent
    participant N as NemoClaw Sandbox
    participant AV as Alpha Vantage
    participant FH as Finnhub
    participant SE as SEC EDGAR
    participant B as ⛔ Blocked

    T->>N: Apply financial-research-policy.yaml
    T->>R: full_research_pack(ticker)

    R->>AV: GLOBAL_QUOTE + EARNINGS + INCOME_STATEMENT
    AV-->>R: Price, EPS history, revenue

    R->>FH: stock/recommendation + company-news + stock/metric
    FH-->>R: Analyst ratings, news, P/E, margins

    R->>SE: 10-Q / 10-K filing links
    SE-->>R: Official filings URL

    R->>B: finance.yahoo.com
    B-->>R: ⛔ BLOCKED (logged in TUI)

    R->>B: reddit.com/r/stocks
    B-->>R: ⛔ BLOCKED (logged in TUI)

    R-->>T: market_data.json

    T->>N: openclaw agent — generate_research_brief()
    N-->>T: Structured research brief (Markdown)
```

### File: `diagrams/combined_pipeline.mmd`

```mermaid
flowchart LR
    START([🕖 7am cron]) --> A1

    subgraph A1["Agent 1 — AI Digest"]
        D1[Fetch 24hr data] --> D2[Synthesise digest]
    end

    subgraph DETECT["Signal Detection"]
        D3{arXiv paper mentions<br/>public company?}
    end

    subgraph A2["Agent 2 — Financial Research"]
        D4[Pull market data] --> D5[Generate research brief]
    end

    D6["Master Summary<br/>(connects AI trends → market)"]
    OUT([📁 Output files])

    A1 --> DETECT
    D2 --> D3
    D3 -->|Yes| A2
    D3 -->|No| D6
    A2 --> D6
    D6 --> OUT

    style A1 fill:#e8f5e9
    style A2 fill:#fff8e1
    style DETECT fill:#e3f2fd
    style D6 fill:#f3e5f5
```

---

## 🚀 Mission 6 — Blog Articles (Medium-Ready)

**Instruction to Antigravity agent:**

```
Write all three blog articles in full. Each article should be ~2,000 words,
practitioner-focused, honest about limitations, and ready to copy-paste 
to Medium. Use Claude Sonnet 4.6 for writing. Save each to blog/ directory.
No truncation. No placeholders. Write every section completely.
```

### File: `blog/part1_ai_digest.md` — Article Skeleton

```markdown
---
title: "I Built a Sandboxed AI That Reads arXiv So You Don't Have To"
subtitle: "NemoClaw + Nemotron + arXiv + GitHub + HuggingFace — a daily AI digest agent that can't go rogue"
tags: [ai-agents, nemoclaw, nvidia, llm, arxiv, mlops]
reading_time: 8 min
---

<!-- ANTIGRAVITY: Expand each section to 200-300 words. Keep tone: honest, practitioner-first, no hype. -->

## The Problem

<!-- The information overload problem for ML engineers. 50+ arXiv papers/day. 
     What gets missed. Why Twitter/LinkedIn are noise, not signal. -->

## What Is NemoClaw?

<!-- Explain NemoClaw in one paragraph. OpenShell. Sandboxing. Nemotron. 
     Link to GitHub. Mention alpha status honestly. -->

## The Architecture

<!-- Embed diagrams/architecture_overview.mmd rendered as image -->
<!-- Explain: data fetcher → NemoClaw sandbox → Nemotron → digest output -->

## The Sources (And Why Each Was Chosen)

<!-- arXiv: official API, no rate limit abuse, 5 categories -->
<!-- GitHub: Search API, trending by creation date not just stars -->  
<!-- HuggingFace: models AND papers — the two feeds that matter -->
<!-- Reddit: r/MachineLearning + r/LocalLLaMA — community pulse -->
<!-- Papers With Code: implementation links — the bridge to practice -->

## The Policy File — What Gets Blocked and Why

<!-- Show the ai-digest-policy.yaml -->
<!-- Explain default-deny. Why Twitter/LinkedIn are excluded. -->
<!-- The TUI screenshot: this is your hero image -->

## The Code Walkthrough

<!-- Walk through ai_data_fetcher.py key functions -->
<!-- Walk through ai_digest_agent.py prompt engineering -->

## Running It

<!-- Step by step: NemoClaw install, policy apply, python run -->
<!-- Include terminal output screenshot -->

## Sample Output

<!-- Show a real digest section — papers, repos, community themes -->

## Honest Limitations

<!-- Alpha status of NemoClaw. WSL2 Ollama issues. 25 calls/day Alpha Vantage. 
     What breaks in production. What to do about it. -->

## What's Next

<!-- Tease Part 2: same sandbox, financial research agent -->
<!-- Tease Part 3: two agents talking to each other -->
```

### File: `blog/part2_financial_research.md` — Article Skeleton

```markdown
---
title: "Same Sandbox, Now It Reads Earnings: NemoClaw Financial Research Agent"
subtitle: "Alpha Vantage + Finnhub + SEC EDGAR — zero Yahoo Finance, zero scraping fragility"
tags: [ai-agents, nemoclaw, financial-ai, alpha-vantage, llm]
reading_time: 8 min
---

## Why Financial Data Is Hard for AI Agents

<!-- Bot detection. Yahoo Finance blocking. Unofficial APIs. Legal grey areas. 
     The "trust" problem with LLM financial output. -->

## The Source Stack (Free, Official, Reliable)

<!-- Alpha Vantage: 25 free calls/day, JSON, income statement + EPS -->
<!-- Finnhub: 60 calls/min free, analyst ratings, news, metrics -->
<!-- SEC EDGAR: unlimited, official government data, unimpeachable -->
<!-- Why Yahoo Finance is excluded: not spite, practical engineering -->

## The Policy File

<!-- Show financial-research-policy.yaml -->
<!-- Highlight: yahoo finance and reddit are explicitly denied -->
<!-- The wow moment: TUI shows ⛔ BLOCKED when agent tries yahoo finance -->

## The Data Layer

<!-- Walk through financial_data.py three source functions -->
<!-- Show full_research_pack() output structure -->

## The Research Agent

<!-- Walk through financial_research_agent.py -->
<!-- Explain the prompt engineering for structured brief -->
<!-- Show the disclaimer — why it matters legally and editorially -->

## Demo: NVDA vs AMD vs INTC

<!-- Show the comparison table output -->
<!-- Screenshot of TUI blocking yahoo finance mid-run -->
<!-- Show sample research brief for NVDA -->

## What the Agent Cannot Do

<!-- Not a trading bot. Not real-time (Alpha Vantage 15min delay on free).
     Not a substitute for analyst research. Be explicit. -->

## Running It

<!-- Step by step terminal commands -->

## What's Next

<!-- Tease Part 3: both agents combined, arXiv paper triggers financial brief -->
```

### File: `blog/part3_combined_pipeline.md` — Article Skeleton

```markdown
---
title: "Two NemoClaw Agents Talking to Each Other: From arXiv Paper to Stock Brief in One Run"
subtitle: "Agentic orchestration, market signal detection, and what enterprise AI pipelines actually look like"
tags: [ai-agents, nemoclaw, multi-agent, mlops, enterprise-ai]
reading_time: 10 min
---

## The Idea

<!-- One pipeline: AI digest detects a paper about NVIDIA's Blackwell architecture 
     → automatically triggers a financial research brief for NVDA.
     This is the production pattern. This is what enterprises are building. -->

## The Orchestrator

<!-- Walk through orchestrator.py -->
<!-- Explain detect_market_signals() — keyword to ticker mapping -->
<!-- Show the trigger logic -->

## The Combined Policy

<!-- Both agents in one sandbox. Superset of both policies. -->

## Demo Run

<!-- Full terminal output: Phase 1 → Phase 2 → Phase 3 → Phase 4 -->
<!-- Screenshot: master_summary.md output -->
<!-- Screenshot: TUI showing blocked requests from both agents -->

## What This Looks Like in Enterprise

<!-- Replace cron with Airflow. Replace markdown with Confluence push.
     Replace Nemotron with internal model. Same architecture.
     This is the BKM for agentic pipelines in regulated orgs. -->

## Scaling Considerations

<!-- Rate limits table: Alpha Vantage (25/day) → upgrade path
     Finnhub (60/min) → enterprise tier
     arXiv (polite crawling) → no limit
     GitHub (5000/hr authenticated) → fine for daily -->

## Production Gotchas

<!-- NemoClaw alpha status — don't run in prod yet.
     WSL2 + local Ollama networking — use cloud inference fallback.
     Agent hallucination on financials — always cite sources.
     Policy drift — version control your policy YAML files. -->

## The Architecture in Full

<!-- Embed diagrams/combined_pipeline.mmd -->

## Final Thoughts

<!-- What NemoClaw gets right. What's still rough. 
     Where this goes in 12 months when it leaves alpha. -->
```

---

## 🚀 Mission 7 — Screenshots via Browser Agent

**Instruction to Antigravity Browser Sub-Agent:**

```
Capture the following screenshots and save them to screenshots/ directory.
For each: navigate to the target, wait for load, capture full page.
```

| Screenshot | Target | Filename |
|---|---|---|
| NemoClaw TUI showing blocked request | Run `nemoclaw my-assistant monitor` in terminal, trigger agent | `screenshots/01_tui_blocked_request.png` |
| Agent 1 terminal output | Run `python ai_digest_agent.py` | `screenshots/02_agent1_terminal_output.png` |
| Agent 2 terminal output | Run `python financial_research_agent.py` | `screenshots/03_agent2_terminal_output.png` |
| Daily digest sample | Open `sample_output/daily_digest_sample.md` in browser | `screenshots/04_digest_output.png` |
| NVDA research brief | Open `sample_output/NVDA_brief.md` in browser | `screenshots/05_nvda_brief.png` |
| Combined pipeline run | Run `python orchestrator.py` | `screenshots/06_combined_pipeline.png` |
| Architecture diagram | Render `diagrams/architecture_overview.mmd` in browser | `screenshots/07_architecture_diagram.png` |

**Antigravity Browser Agent instruction:**
```
For screenshots 01, 02, 03, 06: open a split terminal, run the command
on the left, capture the full terminal output once it completes.

For screenshots 04, 05: render the markdown file using grip or a browser
extension that renders GitHub-flavoured markdown. Capture full page.

For screenshot 07: use mermaid.live to render the diagram, capture it,
save as PNG with white background.

Name all files exactly as specified in the table above.
```

---

## 🚀 Mission 8 — README

**Instruction to Antigravity agent:**

```
Write the complete README.md for the nemoclaw-agents/ project.
Include all sections below. Do not truncate. Write it publication-ready.
```

### File: `README.md`

```markdown
# NemoClaw Agents — AI Digest + Financial Research

> Two production-grade AI research agents running inside NVIDIA NemoClaw's
> security sandbox. Built with Claude Sonnet 4.6. Fully local. Zero cloud cost.

[![NemoClaw](https://img.shields.io/badge/NemoClaw-alpha-orange)](https://github.com/NVIDIA/NemoClaw)
[![Model](https://img.shields.io/badge/model-claude--sonnet--4.6-blue)](https://anthropic.com)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Status](https://img.shields.io/badge/status-blog--demo-yellow)]()

---

## What This Is

Two NemoClaw-sandboxed AI agents:

| Agent | Purpose | Sources |
|---|---|---|
| **AI Digest** | Daily 24hr digest of AI research activity | arXiv · GitHub · HuggingFace · Reddit |
| **Financial Research** | Earnings analysis and research briefs | Alpha Vantage · Finnhub · SEC EDGAR |
| **Orchestrator** | Connects both: arXiv paper → auto financial brief | Both |

**The security angle:** Every agent runs inside NemoClaw's sandbox.
Network policy controls exactly which domains the agent can reach.
Blocked requests are logged in real time. Nothing leaks.

---

## Architecture

```mermaid
<!-- INSERT architecture_overview.mmd content here -->
```

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| OS | Ubuntu 22.04+ or WSL2 | Windows WSL2 supported (with caveats) |
| Docker | Latest | Required for NemoClaw sandbox |
| Node.js | 22+ | Required for NemoClaw CLI |
| Python | 3.10+ | For agent code |
| Ollama | Latest | For local Nemotron inference |
| NVIDIA GPU | 24GB VRAM | For `nemotron-3-nano:30b` locally |
| NVIDIA API Key | Free | Fallback to cloud inference if no GPU |

> **No 24GB GPU?** Use NVIDIA cloud inference (free API key at build.nvidia.com).
> The demo still works. Local inference is optional.

---

## Quick Start

### 1. Install NemoClaw

```bash
curl -fsSL https://www.nvidia.com/nemoclaw.sh | bash
nemoclaw my-assistant connect
```

### 2. Clone This Repo

```bash
git clone https://github.com/YOUR_USERNAME/nemoclaw-agents
cd nemoclaw-agents
python -m venv .venv && source .venv/bin/activate
```

### 3. Set Up Environment Variables

```bash
cp .env.example .env
# Edit .env and add your free API keys:
# GITHUB_TOKEN      — github.com/settings/tokens (no scopes needed)
# REDDIT_CLIENT_ID  — reddit.com/prefs/apps
# REDDIT_SECRET     — reddit.com/prefs/apps
# HF_TOKEN          — huggingface.co/settings/tokens
# ALPHA_VANTAGE_KEY — alphavantage.co/support/#api-key
# FINNHUB_KEY       — finnhub.io/register
```

### 4. Apply NemoClaw Policy

```bash
# Agent 1
nemoclaw my-assistant policy apply agent1_ai_digest/ai-digest-policy.yaml

# Agent 2
nemoclaw my-assistant policy apply agent2_financial/financial-research-policy.yaml
```

### 5. Run Agent 1 — AI Digest

```bash
cd agent1_ai_digest
pip install -r requirements.txt
python ai_digest_agent.py
```

In a second terminal — watch the sandbox:
```bash
nemoclaw my-assistant monitor
# You'll see ⛔ BLOCKED: twitter.com in real time
```

### 6. Run Agent 2 — Financial Research

```bash
cd agent2_financial
pip install -r requirements.txt
python financial_research_agent.py
```

### 7. Run Combined Pipeline

```bash
cd agent3_combined
python orchestrator.py
```

---

## Output Files

| File | Description |
|---|---|
| `agent1_ai_digest/sample_output/daily_digest_YYYYMMDD.md` | Full AI digest |
| `agent2_financial/sample_output/NVDA_brief_YYYYMMDD.md` | NVDA research brief |
| `agent2_financial/sample_output/comparison_NVDA_AMD_INTC.md` | Head-to-head comparison |
| `agent3_combined/output/master_summary.md` | Combined pipeline master summary |

---

## Free API Keys Reference

| API | URL | Free Tier |
|---|---|---|
| Alpha Vantage | alphavantage.co/support/#api-key | 25 calls/day |
| Finnhub | finnhub.io/register | 60 calls/min |
| GitHub | github.com/settings/tokens | 5,000/hr (authenticated) |
| Reddit | reddit.com/prefs/apps | Generous |
| HuggingFace | huggingface.co/settings/tokens | Generous |
| SEC EDGAR | No key required | Unlimited |

---

## Known Limitations

- NemoClaw is **alpha software** (March 2026). Do not use in production.
- Local Ollama on WSL2 has networking issues — use NVIDIA cloud inference fallback.
- Alpha Vantage free tier: 25 calls/day. For 3 tickers × 3 endpoints = 9 calls per run.
- Digest agent avoids Twitter/X — by design, not limitation. Unverified sources excluded.
- Financial output is **research only** — not investment advice.

---

## Blog Series

This repo supports a three-part Medium blog series:

| Part | Article | Link |
|---|---|---|
| 1 | AI Digest Agent | `blog/part1_ai_digest.md` |
| 2 | Financial Research Agent | `blog/part2_financial_research.md` |
| 3 | Combined Pipeline | `blog/part3_combined_pipeline.md` |

---

## Built With

- [NVIDIA NemoClaw](https://github.com/NVIDIA/NemoClaw) — security sandbox
- [Claude Sonnet 4.6](https://anthropic.com) — agent reasoning
- [Nemotron-3-nano:30b](https://build.nvidia.com) — local inference via Ollama
- [arXiv API](https://arxiv.org/help/api) — research papers
- [Alpha Vantage](https://alphavantage.co) — financial data
- [Finnhub](https://finnhub.io) — analyst data
- [SEC EDGAR](https://sec.gov/edgar) — official filings

---

## Disclaimer

Financial research output from Agent 2 is for educational and demonstration
purposes only. It is not investment advice. Do not make financial decisions
based on agent output.

---

## License

MIT — see [LICENSE](LICENSE)
```

---

## 🚀 Mission 9 — Final Verification

**Instruction to Antigravity agent:**

```
Run the following verification checklist. Use the terminal for each check.
Produce a verification_report.md artifact listing pass/fail for each item.
```

```bash
# Checklist — run each, record output

# 1. Project structure
find nemoclaw-agents -type f | sort

# 2. Python syntax check — all agent files
python -m py_compile agent1_ai_digest/ai_data_fetcher.py && echo "✅ PASS"
python -m py_compile agent1_ai_digest/ai_digest_agent.py && echo "✅ PASS"
python -m py_compile agent2_financial/financial_data.py && echo "✅ PASS"
python -m py_compile agent2_financial/financial_research_agent.py && echo "✅ PASS"
python -m py_compile agent3_combined/orchestrator.py && echo "✅ PASS"

# 3. YAML policy validation
python -c "import yaml; yaml.safe_load(open('agent1_ai_digest/ai-digest-policy.yaml'))" && echo "✅ PASS"
python -c "import yaml; yaml.safe_load(open('agent2_financial/financial-research-policy.yaml'))" && echo "✅ PASS"

# 4. Mermaid diagram syntax check
npx -y @mermaid-js/mermaid-cli -i diagrams/architecture_overview.mmd -o /tmp/test.png && echo "✅ PASS"

# 5. README completeness
wc -l README.md   # Should be 150+ lines

# 6. Blog word count
wc -w blog/part1_ai_digest.md
wc -w blog/part2_financial_research.md
wc -w blog/part3_combined_pipeline.md
# Each should be 1800+ words when fully expanded

# 7. Screenshots present
ls screenshots/ | wc -l   # Should be 7

# 8. Git status
git status
git add -A && git commit -m "feat: nemoclaw two-agent blog series — complete"
```

---

## 📋 Antigravity Mission Summary

| Mission | Task | Output |
|---|---|---|
| 1 | Scaffold project structure | Directory tree + `implementation_plan.md` |
| 2 | Agent 1 full code | `agent1_ai_digest/*.py` + policy YAML |
| 3 | Agent 2 full code | `agent2_financial/*.py` + policy YAML |
| 4 | Combined orchestrator | `agent3_combined/orchestrator.py` |
| 5 | Mermaid diagrams | `diagrams/*.mmd` (4 files) |
| 6 | Blog articles | `blog/*.md` (3 full articles) |
| 7 | Screenshots | `screenshots/*.png` (7 files) via Browser Agent |
| 8 | README | `README.md` — publication-ready |
| 9 | Verification | `verification_report.md` artifact |

---

## 🔑 API Keys Checklist

Before running any mission, confirm these are in your `.env` file:

```bash
GITHUB_TOKEN=ghp_...          # github.com/settings/tokens
REDDIT_CLIENT_ID=...           # reddit.com/prefs/apps → script app
REDDIT_SECRET=...              # reddit.com/prefs/apps → secret
HF_TOKEN=hf_...                # huggingface.co/settings/tokens
ALPHA_VANTAGE_KEY=...          # alphavantage.co/support/#api-key
FINNHUB_KEY=...                # finnhub.io/register
NVIDIA_API_KEY=nvapi-...       # build.nvidia.com (for cloud inference)
```

All keys are **free**. No credit card required for any of them.

---

## ⚠️ Honest Caveats for the Blog

Include these in every article. Your readers respect the transparency:

```
✅ Fully working demo on Ubuntu 22.04 + NVIDIA cloud inference
⚠️  NemoClaw is March 2026 alpha — do not use in production
⚠️  WSL2 + local Ollama networking is still buggy — use cloud inference
⚠️  Alpha Vantage free tier: 25 calls/day — plan your demo accordingly
⚠️  Financial output is research only — not investment advice
⛔ Twitter/X and Yahoo Finance excluded by design — unverified/bot-blocked
```

---

*Built for the Amar NemoClaw Blog Series — April 2026*  
*Model: Claude Sonnet 4.6 | Platform: Google Antigravity AgentKit 2.0*
