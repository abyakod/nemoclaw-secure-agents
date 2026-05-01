# orchestrator.py
# Combined pipeline: AI Digest Agent → Financial Research Agent
# Trigger: arXiv paper about a company's tech → auto financial brief
#
# This demonstrates the core production pattern for multi-agent systems:
# Agent 1 (research) drives the agenda; Agent 2 (financial) responds to signals.
# Both agents run inside the NemoClaw sandbox under combined-policy.yaml.

import sys
import json
sys.path.insert(0, "../agent1_ai_digest")
sys.path.insert(0, "../agent2_financial")

from ai_data_fetcher import fetch_all
from ai_digest_agent import generate_digest, run_agent
from financial_data import full_research_pack
from financial_research_agent import generate_research_brief
from datetime import datetime
import os

os.makedirs("output", exist_ok=True)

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

    with open("output/ai_world_raw.json", "w") as f:
        json.dump(data, f, indent=2)

    print("\n🧠 Phase 1: Generating AI digest...")
    digest = generate_digest(data)
    with open("output/daily_digest.md", "w") as f:
        f.write(digest)
    print("  ✅ AI Digest saved to output/daily_digest.md")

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
        print(f"  ✅ {ticker} brief saved to output/{ticker}_brief.md")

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
    run_combined_pipeline()
