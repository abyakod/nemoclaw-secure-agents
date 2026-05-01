# financial_research_agent.py
# NemoClaw-sandboxed financial research agent
# Produces structured research briefs for public companies
# Disclaimer: research only — not investment advice
#
# NOTE: In the NemoClaw sandbox, outbound requests are controlled by
# financial-research-policy.yaml. Any attempt to call finance.yahoo.com
# or reddit.com will be blocked and logged in the TUI — by design.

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
