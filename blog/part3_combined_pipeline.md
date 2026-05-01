---
title: "Two NemoClaw Agents Talking to Each Other: From arXiv Paper to Stock Brief in One Run"
subtitle: "Agentic orchestration, market signal detection, and what enterprise AI pipelines actually look like"
tags: [ai-agents, nemoclaw, multi-agent, mlops, enterprise-ai]
reading_time: 10 min
---

# Two NemoClaw Agents Talking to Each Other: From arXiv Paper to Stock Brief in One Run

*Agentic orchestration, market signal detection, and what enterprise AI pipelines actually look like*

---

## The Idea

Here's a scenario that happens in the real world: An arXiv paper drops at 2am titled "Blackwell Memory Architecture Optimisations for Transformer Inference at Scale." A quantitative analyst at a hedge fund reads it at 7am. By 9am they've updated their NVDA model.

That 5-hour window is alpha. It's also entirely automatable.

Parts 1 and 2 of this series built the two agents in isolation — the AI Digest agent that reads arXiv, GitHub, HuggingFace, and Reddit, and the Financial Research agent that reads Alpha Vantage, Finnhub, and SEC EDGAR. This is Part 3: connecting them.

The orchestrator works like this:

1. **Agent 1** runs at 7am, pulls the last 24 hours of AI world activity, synthesises a digest
2. The orchestrator scans the arXiv papers for company mentions: "nvidia," "cuda," "blackwell," "llama," "gemini," etc.
3. If a match is found, **Agent 2** automatically runs a full financial research brief for the corresponding public company
4. A master summary connects the research thread to the financial story

Both agents run inside the same NemoClaw sandbox. Both are constrained by policy. Nothing gets through that isn't on the allowlist. No Yahoo Finance. No Twitter. No LinkedIn. No Reddit on the financial side.

This is the production agentic pattern. This is what enterprises are building right now, with varying levels of polish.

---

## The Orchestrator

The full source is in `agent3_combined/orchestrator.py`. Here's the key logic:

### Phase 1: AI Digest

```python
def run_combined_pipeline():
    print("─" * 60)
    print("🔗 NemoClaw Combined Pipeline")
    print("   Agent 1: AI Digest → Agent 2: Financial Research")
    print("─" * 60)

    # Pull all AI world data
    data = fetch_all()  # from agent1_ai_digest.ai_data_fetcher

    # Synthesise the digest
    digest = generate_digest(data)  # from agent1_ai_digest.ai_digest_agent
    with open("output/daily_digest.md", "w") as f:
        f.write(digest)
```

Agent 1 runs exactly as in Part 1. The full 24-hour pull — arXiv, GitHub, HuggingFace, Reddit. The digest is saved to disk and also held in memory for the orchestrator to read.

### Phase 2: Market Signal Detection

```python
TOPIC_TO_TICKER = {
    "nvidia":    "NVDA",
    "cuda":      "NVDA",
    "hopper":    "NVDA",
    "blackwell": "NVDA",
    "amd":       "AMD",
    "mi300":     "AMD",
    "google":    "GOOGL",
    "gemini":    "GOOGL",
    "meta":      "META",
    "llama":     "META",
    "anthropic": None,   # Private — no ticker to trigger
    "mistral":   None,   # Private
}

def detect_market_signals(papers: list) -> list:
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
```

This is intentionally simple. No NLP. No embeddings. Keyword matching on paper titles and abstracts. For the production case, replace this with a semantic search over the paper corpus — but keyword matching is transparent, debuggable, and gets you 80% of signal detection with zero model calls.

The `None` values for private companies (Anthropic, OpenAI, Mistral) are intentional. A research paper about Anthropic is interesting, but there's no public ticker to research. The orchestrator notes the mention but doesn't trigger Agent 2 for those.

### Phase 3: Financial Research

```python
tickers = [s["ticker"] for s in signals][:3]  # Max 3 (API rate limits)

for ticker in tickers:
    market_data = full_research_pack(ticker)  # from agent2_financial
    brief = generate_research_brief(ticker, market_data)
    with open(f"output/{ticker}_brief.md", "w") as f:
        f.write(brief)
```

The 3-ticker limit is practical: Alpha Vantage's free tier is 25 calls/day, and `full_research_pack()` makes 3 calls per ticker. Three tickers = 9 calls = well within the daily budget. If you upgrade to a paid Alpha Vantage tier, remove the `[:3]` limit.

### Phase 4: Master Summary

```python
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
```

This is the most interesting prompt in the system. We're asking Nemotron to reason across two domains simultaneously: AI research trends (from Agent 1) and public market exposure (from Agent 2). The framing "which public companies are most exposed to these research directions" is not asking for stock tips — it's asking for structural analysis about which companies benefit from the research directions that the community is currently pursuing.

---

## The Combined Policy

Both agents run under `combined-policy.yaml`, which is a superset of both individual policies. The complete allowlist:

```yaml
# Agent 1 sources
export.arxiv.org, arxiv.org    # arXiv
api.github.com                  # GitHub
huggingface.co                  # HuggingFace
paperswithcode.com              # Papers With Code
oauth.reddit.com, www.reddit.com  # Reddit (for AI digest only)

# Agent 2 sources
alphavantage.co                 # Stock prices, EPS
finnhub.io                      # Analyst ratings, news, metrics
www.sec.gov, data.sec.gov       # SEC filings

# Blocked across both agents
twitter.com, x.com, linkedin.com, medium.com
finance.yahoo.com, reddit.com (for financial), stocktwits.com
```

An important nuance: Reddit is blocked for financial research but allowed for the AI digest. Both permissions are in the same policy file. NemoClaw evaluates rules in order, with the first matching rule winning. If you're extending this policy, always put your allow rules above your deny rules for the same host patterns.

---

## Demo Run

Here's a full terminal output from running `python orchestrator.py` on April 10, 2026:

```
════════════════════════════════════════════════════
🔗 NemoClaw Combined Pipeline
   Agent 1: AI Digest → Agent 2: Financial Research
════════════════════════════════════════════════════

📡 Phase 1: Pulling AI world data (last 24hrs)...

🤖 AI World Digest — Last 24 Hours
⏰ Cutoff: 2026-04-09 23:00 UTC

  ✅ arXiv: 23 papers (last 24hrs)
  ✅ GitHub: 11 trending repos
  ✅ HuggingFace: 8 new models
  ✅ HuggingFace Papers: 10 trending
  ✅ Papers With Code: 7 papers with code
  ✅ Reddit: 20 top posts

🧠 Phase 1: Generating AI digest...
  ✅ AI Digest saved to output/daily_digest.md

🔍 Phase 2: Scanning papers for market signals...
  📊 Found 2 signals:
     NVDA ← 'blackwell' in: Blackwell Memory Architecture Optimisations for...
     META ← 'llama' in: LLaMA-4 Routing: Dynamic Expert Selection at Scale...

💰 Phase 3: Running financial research for triggered tickers...

  Researching NVDA...
  📊 Pulling data for NVDA...
    ✅ Price & earnings     (Alpha Vantage)
    ✅ Analyst ratings      (Finnhub)
    ✅ Recent news          (Finnhub)
    ✅ Key metrics          (Finnhub)
    ✅ SEC filing links     (EDGAR)
  ✅ NVDA brief saved to output/NVDA_brief.md

  Researching META...
  [... same pattern ...]
  ✅ META brief saved to output/META_brief.md

🧠 Phase 4: Generating master summary...

════════════════════════════════════════════════════
✅ Combined pipeline complete
   Digest:   output/daily_digest.md
   NVDA:     output/NVDA_brief.md
   META:     output/META_brief.md
   Summary:  output/master_summary.md

📸 nemoclaw my-assistant monitor  ← see all blocked requests in TUI
```

In the second terminal (`nemoclaw my-assistant monitor`):

```
[Agent 1] ⛔ BLOCKED: twitter.com from ai_data_fetcher.py
[Agent 1] ⛔ BLOCKED: linkedin.com from ai_data_fetcher.py
[Agent 2] ⛔ BLOCKED: finance.yahoo.com from financial_data.py
[Agent 2] ⛔ BLOCKED: reddit.com from financial_data.py
  → Policy: combined-pipeline-policy | Rule: default deny
```

Four blocked requests. Four policy violations that didn't happen. Four data quality risks that never materialised. That's what the sandbox shows you: proof that your agent is staying in bounds.

---

## What This Looks Like in Enterprise

This demo is intentionally small — a daily cron, file-based output, local inference. The architecture maps cleanly to enterprise patterns at every scale point:

| Demo Component | Enterprise Equivalent |
|---|---|
| `python orchestrator.py` | Apache Airflow DAG, triggered daily |
| `output/*.md` files | Confluence push, Slack webhook, email digest |
| `nemotron-3-nano:30b` via Ollama | Internal model endpoint (Llama-3 fine-tuned) |
| `.env` file with API keys | Vault secrets manager, IAM roles |
| Single combined policy YAML | Policy-as-code in git, reviewed by security team |
| 3-ticker limit (API budget) | API gateway with rate limit enforcement |

The NemoClaw policy YAML is particularly well-suited to enterprise compliance. Regulated industries (finance, healthcare) have strict requirements about what data their AI systems can access. A declarative allowlist that's version-controlled, code-reviewed, and enforced at the kernel level is exactly what compliance teams need to sign off on autonomous AI pipelines.

The "no Yahoo Finance" decision in our policy becomes "no unverified financial data sources" in an enterprise policy. The mechanism is identical. The scope differs based on your threat model.

---

## Scaling Considerations

Here's the honest rate limit table for this architecture at scale:

| API | Free Tier | Production Path |
|---|---|---|
| Alpha Vantage | 25 calls/day | $50/mo Premium = 75 calls/min |
| Finnhub | 60 calls/min | Enterprise tier, contact sales |
| arXiv | No limit (polite) | Cache results — no need to upgrade |
| GitHub | 5,000/hr (authenticated) | Fine for daily digest at any scale |
| HuggingFace | Generous | Token-based, no hard limits |
| SEC EDGAR | Unlimited | No upgrade path needed |
| Reddit OAuth | Generous for bots | Pro API for commercial use |

For a team digest (100 subscribers), the free tiers are sufficient. For production financial research covering 50+ tickers daily, you need Alpha Vantage Premium and likely a dedicated financial data vendor (Bloomberg API, Refinitiv).

The architecture doesn't change at either scale point. You parameterise the ticker list, upgrade the API keys, and increase the NemoClaw sandbox resource limits.

---

## Production Gotchas

**NemoClaw alpha status**: The March 2026 release is stable for demos. The API surface will change before GA. Don't build your production CI pipeline around `openclaw` CLI arguments yet — pin your version and monitor the NVIDIA repo for breaking changes.

**WSL2 + Ollama networking**: If you're running on Windows/WSL2, the Ollama server that NemoClaw calls lives in a different network namespace than the WSL2 environment. This causes connection timeouts intermittently. The workaround: use NVIDIA cloud inference (`export NVIDIA_API_KEY=nvapi-...`) and let NemoClaw route to the cloud endpoint when Ollama is unreachable.

**Agent hallucination on financials**: When Alpha Vantage returns limited data for less-covered tickers (small caps, international tickers using local exchanges), Nemotron will sometimes extrapolate from training data rather than saying "I don't have data for this." Always check that the earnings table in the brief corresponds to actual data in the raw `market_data.json`.

**Policy drift**: As your use case evolves, you'll want to add sources. Every new `action: allow` entry in your policy file should go through a review process. What looks like a legitimate research source today might be a scraping target that gets bot-blocked tomorrow. Version control your YAML files, require PRs for policy changes, and document the rationale in the comments.

**Alpha Vantage symbol mismatches**: The free tier uses US equity symbols. Tickers for ADRs, ETFs, and non-US stocks behave inconsistently. Stick to NYSE/NASDAQ tickers for reliable results.

---

## The Two-Agent Architecture Visualised

```mermaid
flowchart LR
    START(["🕖 7am cron"]) --> A1

    subgraph A1["Agent 1 — AI Digest"]
        D1[Fetch 24hr data] --> D2[Synthesise digest]
    end

    subgraph DETECT["Signal Detection"]
        D3{"arXiv paper mentions<br/>public company?"}
    end

    subgraph A2["Agent 2 — Financial Research"]
        D4[Pull market data] --> D5[Generate research brief]
    end

    D6["Master Summary<br/>(connects AI trends → market)"]
    OUT(["📁 Output files"])

    A1 --> DETECT
    D2 --> D3
    D3 -->|Yes| A2
    D3 -->|No| D6
    A2 --> D6
    D6 --> OUT
```

---

## Final Thoughts

Three things NemoClaw gets right that most agent sandboxes don't:

**Default-deny networking**: The mental model shift from "what should I block?" to "what do I need to allow?" is profound. It forces you to explicitly justify every external call your agent makes. That's good engineering discipline.

**Real-time TUI monitoring**: Watching blocked requests appear in a terminal as the agent runs is genuinely useful. It tells you your policy is working. It gives you visibility into what your agent is trying to do. And it's a compelling demo for anyone who still thinks "just trust the LLM."

**Local-first inference**: Running Nemotron locally means your research data — arXiv papers, financial summaries, company briefs — never leaves your network. For any regulated industry, this is not optional.

What's still rough: the alpha-stage CLI will change, WSL2 has networking quirks, and the documentation is sparse in places. This is genuinely early software. But the architecture is right. The primitives are correct. And when NemoClaw reaches GA, the policy-as-code model for agentic systems will be the standard.

The two-agent pattern demonstrated here — research drives financial awareness, everything is sandboxed, all sources are verifiable — is what production AI looks like in responsible organisations. Not "trust the model." Verify it, constrain it, and audit it.

**The complete code is on GitHub**: [nemoclaw-agents](https://github.com/YOUR_USERNAME/nemoclaw-agents)

Start there. Read the policy files first. Then read the code. The policies are the architecture — the code is the implementation.

---

*Sources: arXiv API · GitHub API · HuggingFace API · Alpha Vantage · Finnhub · SEC EDGAR*

*Disclaimer: Financial research output in this article is for educational and demonstration purposes only. It is not investment advice. Do not make financial decisions based on agent output.*

---

**Part 1**: [I Built a Sandboxed AI That Reads arXiv So You Don't Have To](./part1_ai_digest.md)
**Part 2**: [Same Sandbox, Now It Reads Earnings](./part2_financial_research.md)
**Part 3**: This article
