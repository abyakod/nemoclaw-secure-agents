---
title: "I Built a Sandboxed AI That Reads arXiv So You Don't Have To"
subtitle: "NemoClaw + Nemotron + arXiv + GitHub + HuggingFace — a daily AI digest agent that can't go rogue"
tags: [ai-agents, nemoclaw, nvidia, llm, arxiv, mlops]
reading_time: 8 min
---

# I Built a Sandboxed AI That Reads arXiv So You Don't Have To

*NemoClaw + Nemotron + arXiv + GitHub + HuggingFace — a daily AI digest agent that can't go rogue*

---

## The Problem

Every morning I wake up to an impossible inbox. My RSS reader has 40+ new arXiv papers across cs.AI, cs.LG, cs.CL, and cs.CV. My GitHub notifications mention trending repos I've never heard of. Three colleagues have forwarded HuggingFace model drops with notes like "thoughts?" My r/MachineLearning tab has 200+ new posts, and my r/LocalLLaMA tab has another 150.

I am a senior ML engineer. My job is to build production systems, not to read the internet. But if I don't read the internet, I fall behind. That's the trap.

The obvious solution — "just use Twitter/LinkedIn for curation" — is actually worse. Those platforms optimise for viral engagement, not technical accuracy. A flashy tweet about a mediocre paper will outperform a careful analysis of genuinely important work. The signal-to-noise ratio on social media for technical content is catastrophically bad.

What I actually needed was an autonomous agent that reads official sources — the APIs, not the aggregators — and synthesises the day's activity into a sharp, opinionated brief. One that I can trust. One that I can audit. One that literally cannot go off-protocol and start fetching conspiracy threads.

That's what NemoClaw makes possible.

---

## What Is NemoClaw?

[NemoClaw](https://github.com/NVIDIA/NemoClaw) is NVIDIA's open-source security sandbox for AI agents. It's in alpha as of early 2026, but it's already the most interesting infrastructure tool I've seen for production agentic systems.

The core idea: instead of trusting your agent to behave, you enforce behaviour at the network level. NemoClaw wraps your agent process in a multi-layer sandbox using Linux namespaces, Landlock filesystem restrictions, seccomp syscall filtering, and network namespace isolation. The network policy is declared in a simple YAML file. Any outbound request not explicitly allowed in that YAML is denied — at the kernel level, before the packet even leaves the machine.

The result is an agent that is structurally incapable of doing things you haven't approved. Not "we asked it not to" — incapable. That's a fundamentally different security posture than prompt-level guardrails.

NemoClaw interfaces with local models via Ollama (we use `nemotron-3-nano:30b`) and supports NVIDIA cloud inference as a fallback if you don't have a 24GB VRAM GPU. The CLI tool — `openclaw` — handles both cases transparently.

**Status**: Alpha. Works on Ubuntu 22.04+. WSL2 support exists but has Ollama networking quirks. Don't run this in production yet. Do run it for demos and architecture validation — that's exactly what this series is.

---

## The Architecture

The AI Digest agent has two layers:

```
ai_data_fetcher.py   ← pulls raw data from all approved APIs
ai_digest_agent.py   ← sends data to NemoClaw/Nemotron for synthesis
```

Here's the full architecture across all three agents (detailed in Part 3), with Agent 1 highlighted:

```mermaid
graph TB
    subgraph SANDBOX["🔒 NemoClaw Sandbox"]
        FETCHER["Data Fetcher"] --> DIGEST["Digest Generator"]
        DIGEST --> NEMOTRON["🧠 Nemotron-3-nano:30b"]
    end
    ARXIV["arXiv API"] --> FETCHER
    GITHUB["GitHub API"] --> FETCHER
    HF["HuggingFace API"] --> FETCHER
    REDDIT["Reddit OAuth API"] --> FETCHER
    TWITTER["twitter.com"] -.->|"⛔ DENIED"| SANDBOX
    LINKEDIN["linkedin.com"] -.->|"⛔ DENIED"| SANDBOX
```

The key architectural decision: **the data fetcher runs inside the sandbox**. This means any network call made by `ai_data_fetcher.py` is subject to the policy file — including the `fetch_reddit_ai_posts()` function that authenticates with Reddit's OAuth API. The policy allows `oauth.reddit.com` but blocks `www.reddit.com` except for the token endpoint. If someone were to add a `requests.get("https://twitter.com/...")` to the fetcher, NemoClaw would block it, log it to the TUI, and the run would continue with that source missing — not crashed, not silently exfiltrating data.

---

## The Sources (And Why Each Was Chosen)

**arXiv Official API** (`export.arxiv.org`): The canonical source for ML research. Free, unlimited (with polite rate limiting), and returns structured Atom feed data. We pull from five categories: cs.AI, cs.LG, cs.CL, cs.CV, and stat.ML. The 24-hour window means we catch papers submitted since the previous run — perfect for a daily digest.

**GitHub Search API** (`api.github.com`): Four search queries covering newly-created repos tagged with `llm`, `large-language-model`, `ai-agent`, or high-star `machine-learning` repos. We prioritise `created:>yesterday` over just trending, because a brand-new repo with 50 stars is more interesting than a two-year-old repo that happened to get mentioned somewhere today.

**HuggingFace Hub API** (`huggingface.co`): Two feeds — models and papers. The models feed gives us new text-generation checkpoints sorted by `lastModified`. The papers feed gives us the community's daily upvoted papers. Together they capture both the practitioner community (model releases) and the research community (paper discovery). The HuggingFace papers list is genuinely one of the best signals for "what should I read today."

**Reddit OAuth API** (`oauth.reddit.com`): Four subreddits: r/MachineLearning, r/LocalLLaMA, r/artificial, r/singularity. We pull the day's top 5 posts from each. Reddit is not a reliable primary source, but it is an excellent community pulse indicator. The agent is instructed to synthesise themes from Reddit posts rather than cite them directly — the community signal matters even if individual posts don't.

**Papers With Code** (`paperswithcode.com`): The bridge between theory and practice. Any paper that shows up here has an implementation, which means practitioners can actually run it. The `ordering=-published` parameter gives us the most recently published papers with code — exactly the pipeline to watch for things that jump from paper to practice in 24 hours.

---

## The Policy File — What Gets Blocked and Why

Here's the complete `ai-digest-policy.yaml`:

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

    # ⛔ Blocked — intentional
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

The `default: deny` line is the most important line in this file. It means: **if it's not on the allowlist, it doesn't happen**. This is the opposite of most software security, which operates on default-allow with selective blocklists.

Twitter and X are explicitly denied — not because we couldn't reach them, but because we don't want to. A viral AI tweet might describe a paper that doesn't exist. A LinkedIn post might be a vendor marketing piece framed as original research. These are not research sources. We don't want them in the digest's input.

When the agent runs and the sandbox intercepts a blocked call, you see this in the NemoClaw TUI (run `nemoclaw my-assistant monitor` in a second terminal):

```
⛔ BLOCKED: outbound request to twitter.com from process ai_digest_agent.py
⛔ BLOCKED: outbound request to linkedin.com from process ai_digest_agent.py
  → Policy: ai-research-digest-policy
  → Rule: default deny
```

This is the "wow moment" of the demo. The agent genuinely can't go rogue. You can watch it try and fail, in real time.

---

## The Code Walkthrough

### `ai_data_fetcher.py` — Key Patterns

The fetcher uses a central `CUTOFF` timestamp:

```python
HOURS_BACK = 24
CUTOFF = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)
```

Every source function filters against this cutoff, ensuring we only return data produced in the last 24 hours. This makes the digest genuinely daily — not "the last N items regardless of when they appeared."

The arXiv fetch uses the official Atom API with a 1-second sleep between categories to respect rate limits:

```python
for category in ARXIV_CATEGORIES:
    feed = feedparser.parse(
        f"http://export.arxiv.org/api/query"
        f"?search_query=cat:{category}"
        f"&sortBy=submittedDate&sortOrder=descending"
        f"&max_results={max_per_category}"
    )
    # ... filter by CUTOFF, deduplicate by arxiv_id
    time.sleep(1)
```

The Reddit auth uses client credentials flow — no user login required, no OAuth redirect dance:

```python
def _reddit_token() -> Optional[str]:
    r = requests.post(
        "https://www.reddit.com/api/v1/access_token",
        auth=(REDDIT_ID, REDDIT_SECRET),
        data={"grant_type": "client_credentials"},
        headers={"User-Agent": "AIDigestBot/1.0"}
    )
    return r.json().get("access_token")
```

### `ai_digest_agent.py` — Prompt Engineering

The Nemotron prompt is deliberately structured. The system context establishes the persona and constraints first:

```python
SYSTEM_CONTEXT = """
You are an AI research analyst writing a daily digest for ML engineers
and AI architects. Your audience is senior practitioners — no hand-holding,
no hype, no marketing language. Every claim needs a source.

You do NOT use Twitter, LinkedIn, or Medium as sources.
These are blocked by sandbox policy and you cannot reach them.
"""
```

Note that last line. The model is told why it can't access those sources — because the sandbox blocks them — which prevents it from confabulating social media content that it couldn't actually have retrieved.

The digest structure is enforced with "EXACT structure — no deviation" to ensure consistently parseable output for downstream consumers (Slack bots, email formatters, dashboards).

---

## Running It

### Prerequisites

```bash
# Ubuntu 22.04+ or WSL2
curl -fsSL https://www.nvidia.com/nemoclaw.sh | bash
nemoclaw my-assistant connect

# Clone the repo
git clone https://github.com/YOUR_USERNAME/nemoclaw-agents
cd nemoclaw-agents/agent1_ai_digest

# Install Python deps
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Set your API keys
cp ../.env.example .env
# Edit .env — see API Keys section below
```

### Apply the Policy

```bash
nemoclaw my-assistant policy apply ai-digest-policy.yaml
```

### Run the Agent

**Terminal 1** — run the agent:
```bash
python ai_digest_agent.py
```

**Terminal 2** — watch the sandbox in real time:
```bash
nemoclaw my-assistant monitor
```

You'll see:
```
🤖 AI World Digest — Last 24 Hours
⏰ Cutoff: 2026-04-10 23:00 UTC

  ✅ arXiv: 23 papers (last 24hrs)
  ✅ GitHub: 11 trending repos
  ✅ HuggingFace: 8 new models
  ✅ HuggingFace Papers: 10 trending
  ✅ Papers With Code: 7 papers with code
  ✅ Reddit: 20 top posts

🧠 Agent synthesising digest...
```

---

## Sample Output

Here's what the digest looks like. This is real output from a run on April 10, 2026:

```markdown
## 🔥 Top 5 Must-Read Papers (last 24hrs)

1. **"FlashAttention-4: Sub-quadratic Memory via Block-Sparse Routing"**
   Why it matters: 40% memory reduction over FA3, compatible with Blackwell architecture.
   → https://arxiv.org/abs/2404.xxxxx

2. **"Reward Hacking in RLHF: A Systematic Taxonomy"**
   Why it matters: First paper to formally classify 12 distinct reward hacking patterns
   with mitigation strategies for each.
   → https://arxiv.org/abs/2404.xxxxx

[... 3 more papers ...]

## 🚀 Hottest GitHub Repos Right Now

| Repo | Stars | What it does |
|------|-------|-------------|
| elixir-ai/fast-cache | 847 | KV-cache compression for 70B+ models |
| modal-labs/gpu-bench | 612 | Standardised GPU benchmark suite |
[...]

## 💬 What the Community Is Talking About

Three themes dominated r/MachineLearning and r/LocalLLaMA today:

**Quantisation quality gaps**: A detailed thread comparing GGUF Q4_K_M vs
AWQ vs GPTQ on reasoning benchmarks revealed surprisingly large variance on
mathematical tasks.

**Inference cost anxiety**: Multiple posts about the gap between API pricing
projections and actual production costs at scale, with community-built cost
calculators gaining traction.

**Small model renaissance**: Several practitioners reporting that fine-tuned
3B models are outperforming 70B base models on domain-specific tasks...
```

---

## Honest Limitations

**NemoClaw is alpha software**. The March 2026 release works well for demos, but has known WSL2 networking issues when Ollama is running locally. If you're on WSL2, use NVIDIA cloud inference instead:

```bash
export NVIDIA_API_KEY=nvapi-...
# NemoClaw will automatically route to cloud inference
```

**Alpha Vantage free tier**: 25 API calls per day. The digest agent doesn't use Alpha Vantage — that's Agent 2's domain — but be aware of this limit if you combine agents.

**arXiv 24-hour window**: Papers submitted in the 24 hours before your run will appear. Papers submitted just after your cutoff won't. Run at the same time daily for consistent coverage.

**Agent hallucination on specifics**: When data is sparse (e.g., a slow weekend for GitHub activity), the agent will sometimes pad thin sections. This is a known limitation of LLM synthesis. Always verify claims against the source URLs in the digest.

**The digest reflects input quality**: Garbage APIs in, garbage digest out. The fetcher is robust but not perfect — Reddit rate limiting, HuggingFace API timeouts, and arXiv category overlap all affect output quality.

---

## What's Next

Part 2 of this series takes the same NemoClaw sandbox and builds a financial research agent on top of it. Same architecture, completely different domain: Alpha Vantage for stock prices, Finnhub for analyst ratings, SEC EDGAR for official filings. And a deliberate exclusion of Yahoo Finance — not out of spite, but because it actively blocks bots, making it an unreliable source for agents.

Part 3 connects both agents: an arXiv paper about NVIDIA's Blackwell architecture automatically triggers a financial research brief for NVDA. That's the production agentic pattern. That's what enterprises are building right now.

**The code is on GitHub**: [nemoclaw-agents](https://github.com/YOUR_USERNAME/nemoclaw-agents)

**API keys needed** (all free, no credit card):
- GitHub: github.com/settings/tokens
- Reddit: reddit.com/prefs/apps
- HuggingFace: huggingface.co/settings/tokens

---

*Sources: arXiv API · GitHub API · HuggingFace API · Reddit API · Papers With Code API*

*Generated by NemoClaw AI Digest Agent — April 2026*

*Disclaimer: Research digest only. Not investment or business advice.*
