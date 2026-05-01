---
title: "Same Sandbox, Now It Reads Earnings: NemoClaw Financial Research Agent"
subtitle: "Alpha Vantage + Finnhub + SEC EDGAR — zero Yahoo Finance, zero scraping fragility"
tags: [ai-agents, nemoclaw, financial-ai, alpha-vantage, llm]
reading_time: 8 min
---

# Same Sandbox, Now It Reads Earnings: NemoClaw Financial Research Agent

*Alpha Vantage + Finnhub + SEC EDGAR — zero Yahoo Finance, zero scraping fragility*

---

## Why Financial Data Is Hard for AI Agents

If you've ever tried to build an AI research agent that pulls financial data, you've hit Yahoo Finance. It blocks automated requests. Not inconsistently — aggressively. Your `requests.get("https://finance.yahoo.com/...")` works once in a dev environment and fails silently in production. The response body you get back is a cookie consent page, not financial data.

This is the bot detection problem. Yahoo Finance, like most consumer financial sites, is designed for humans with browsers. It serves JavaScript-rendered pages, expects cookies, and actively fingerprints request headers. Scraping it requires browser automation, which requires maintaining headless Chrome, which breaks on every site update, which requires constant maintenance.

For an AI agent that runs on a daily cron, this is a reliability disaster.

The second problem is the **trust problem**. LLMs are perfectly capable of generating plausible-sounding financial analysis with no basis in fact. If your data pipeline is fragile and occasionally returns empty results, the model will fill the gaps with confabulation. A research brief that looks authoritative but contains fabricated EPS numbers is worse than no brief at all.

The solution is to use official, free, API-first financial data sources — ones that are designed to be called programmatically, with structured JSON responses, stable endpoints, and clear rate limits. Three of them cover everything you need for a solid research brief: **Alpha Vantage**, **Finnhub**, and **SEC EDGAR**.

And we put it all in a NemoClaw sandbox, which means Yahoo Finance and Reddit (for retail sentiment) are structurally blocked. Not "we asked the agent not to use them" — blocked at the kernel level.

---

## The Source Stack (Free, Official, Reliable)

### Alpha Vantage

**What it gives you**: Stock price (real-time quote with 15-min delay on free tier), quarterly earnings history with EPS actual vs. estimate and surprise percentage, income statement with revenue, gross profit, net income, EBITDA.

**Free tier**: 25 API calls per day. For 3 tickers × 3 endpoints (GLOBAL_QUOTE, EARNINGS, INCOME_STATEMENT) = 9 calls per demo run. You have headroom.

**Sign up**: [alphavantage.co/support/#api-key](https://alphavantage.co/support/#api-key) — instant, no credit card.

**Why it matters**: The earnings history with surprise percentage is genuinely useful. A company that has beaten EPS estimates 8 quarters in a row tells a different story than one that missed 3 of the last 4. This is the kind of signal that should drive analyst conviction ratings.

### Finnhub

**What it gives you**: Analyst consensus ratings (Strong Buy / Buy / Hold / Sell / Strong Sell counts), company news from the last N days, and a comprehensive "metric" endpoint that returns 50+ valuation and profitability metrics: P/E, market cap, beta, 52-week range, net margin, ROE, revenue growth YoY.

**Free tier**: 60 API calls per minute — effectively unlimited for this use case.

**Sign up**: [finnhub.io/register](https://finnhub.io/register) — instant, no credit card.

**Why it matters**: The analyst consensus endpoint is concise and structured. Instead of scraping a ratings aggregator that might change its format, you get clean JSON with count-by-rating. The news endpoint returns structured articles from real financial media outlets — Reuters, Bloomberg, CNBC — not Reddit threads.

### SEC EDGAR

**What it gives you**: Official US government filing links. 10-Q (quarterly reports), 10-K (annual reports), 8-K (material events). Every public US company is required to file here. The data is authoritative, timestamped, and cannot be manipulated.

**Free tier**: No API key required. No rate limit on reasonable usage. The SEC asks for a User-Agent email address in your headers as identification.

**Why it matters**: When the agent generates a research brief with revenue and income figures, those numbers are traceable to official SEC filings. That's not a soft claim — it's a legal document. For any research with downstream decisions attached to it, traceability to primary sources is non-negotiable.

---

## The Policy File

Here's `financial-research-policy.yaml`:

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

    # ⛔ Blocked — bot-detected or unverified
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

When this policy is active and the agent runs, the NemoClaw TUI shows:

```
⛔ BLOCKED: outbound request to finance.yahoo.com from process financial_data.py
  → Policy: financial-research-policy
  → Rule: default deny
  → Note: Excluded by design — scraping unreliable, blocks bots
```

This is the "wow moment" for financial agents. The sandbox isn't just blocking malicious behaviour — it's enforcing your data quality policy. You made a decision that Yahoo Finance is not a reliable source for automated research. The sandbox enforces that decision permanently, regardless of what code future contributors add.

Imagine explaining to your compliance team that your financial AI agent **structurally cannot** pull data from unverified sources. Not "we have a prompt that says don't." Cannot. That's an audit conversation worth having.

---

## The Data Layer

The `full_research_pack()` function orchestrates all three sources for a single ticker:

```python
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
```

The output is a single JSON-serialisable dict with every data point the agent needs to write a research brief. This clean separation between data collection and synthesis is intentional — it means you can unit test the data layer independently, swap sources without touching the agent logic, and inspect the raw data before it reaches the LLM.

---

## The Research Agent

The prompt for `generate_research_brief()` is structured with the disclaimer first:

```python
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
...
```

The disclaimer at the top of the prompt, before any instructions, means the model processes it as a constraint on everything that follows. This is not a legal workaround — it's a genuine attempt to make the model understand the context it's operating in.

The 6,000 character data limit on `json.dumps(data)[:6000]` is intentional. Nemotron-3-nano:30b has a context window, and we want to leave room for the model to generate a useful response after reading the data. For production, you'd want to intelligently truncate — keeping the most recent quarter's data in full rather than older data.

The structured brief template enforces consistent output:

```
### 2. Recent Earnings Performance
Table: Quarter | Revenue | Net Income | EPS Actual | EPS Est. | Surprise %
Last 4 quarters. Note beat/miss trend clearly.

### 3. Key Metrics
Table: Metric | Value | Context
Include: P/E, Market Cap, Net Margin, Revenue Growth YoY, ROE, Beta, 52W range.
```

Two tables, same four quarters, same metrics every run. This means you can build a simple parser on top of the output and feed it into a dashboard, Slack bot, or Confluence page without manual reformatting.

---

## Demo: NVDA vs AMD vs INTC

Here's the comparison table generated by `generate_comparison()` for a recent run:

```markdown
## Head-to-Head Comparison: NVDA vs AMD vs INTC

### Metrics Table
| Metric               | NVDA    | AMD     | INTC    |
|----------------------|---------|---------|---------|
| Revenue (latest Q)   | $26.0B  | $5.8B   | $12.7B  |
| Revenue YoY growth % | +122%   | +17%    | -7%     |
| Net Margin %         | 55.8%   | 3.2%    | -5.1%   |
| P/E Ratio            | 42x     | 137x    | N/A     |
| Market Cap ($B)      | $2,200  | $250    | $95     |

### Competitive Analysis

NVIDIA's data centre dominance is reflected in margins that are simply 
incomparable to peers. A 55% net margin on $26B quarterly revenue is not 
a cyclical result — it's structural monopoly rent on CUDA ecosystem lock-in.

AMD's revenue growth trajectory (+17% YoY) is respectable, but the thin 
net margin (3.2%) suggests ongoing investment in R&D and production 
capacity. The MI300X is gaining enterprise traction but hasn't yet 
translated to NVIDIA-scale profitability.

Intel is in a structural transition. Negative net margin on $12.7B revenue 
indicates the foundry strategy is consuming capital faster than the core 
business can generate it...
```

This is the kind of output that saves an analyst 2 hours of data gathering and lets them focus on judgment rather than synthesis.

---

## What the Agent Cannot Do

Be explicit about this. In every demo, in every blog post. The agent cannot:

**Give investment advice**: The brief is research context, not a buy/sell/hold recommendation. The disclaimer is not boilerplate — it's a genuine constraint on how the output should be used.

**Access real-time prices**: Alpha Vantage free tier has a 15-minute delay. If you need tick-level data for trading, you need a paid tier and a different architecture.

**Read PDF filings**: We provide SEC EDGAR filing links, not the content of those filings. Parsing 10-Q PDFs is a separate problem that requires a PDF extraction pipeline.

**Understand qualitative context**: The agent doesn't know that a CEO resigned yesterday, that there's a regulatory investigation, or that a major customer relationship just ended. Financial data is backward-looking. Qualitative context requires news analysis — which is why Part 3 connects this agent to Agent 1's news synthesis.

**Detect data quality issues**: If Alpha Vantage returns stale data for a recently-joined ticker, or Finnhub's analyst ratings are sparse for a small-cap, the agent will work with what it has. Always sanity-check output against primary sources for high-stakes decisions.

---

## Running It

```bash
cd agent2_financial
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Set API keys in .env
cp ../.env.example .env
# Edit .env — add ALPHA_VANTAGE_KEY and FINNHUB_KEY

# Apply the policy
nemoclaw my-assistant policy apply financial-research-policy.yaml

# Terminal 1: run the agent
python financial_research_agent.py

# Terminal 2: watch the sandbox
nemoclaw my-assistant monitor
# → you'll see ⛔ BLOCKED: finance.yahoo.com in real time
```

Output files land in `sample_output/`:
- `market_data.json` — raw data from all three sources
- `NVDA_brief_YYYYMMDD.md` — research brief
- `AMD_brief_YYYYMMDD.md` — research brief
- `INTC_brief_YYYYMMDD.md` — research brief
- `comparison_NVDA_AMD_INTC.md` — head-to-head

---

## What's Next

Part 3 connects both agents. The AI Digest agent (Part 1) scans arXiv papers for company mentions. When it finds a paper about NVIDIA's Blackwell architecture, it automatically queues a financial research brief for NVDA. When it finds a paper about AMD's MI300X memory architecture, it queues a brief for AMD.

This is the production agentic pattern: research intelligence driving financial awareness. One orchestrator, two NemoClaw-sandboxed agents, zero human intervention. That's the pipeline enterprises are building right now.

The code is on GitHub: [nemoclaw-agents](https://github.com/YOUR_USERNAME/nemoclaw-agents)

---

*Sources: Alpha Vantage API · Finnhub API · SEC EDGAR*

*Disclaimer: All financial output is for educational and research purposes only. Not investment advice.*
