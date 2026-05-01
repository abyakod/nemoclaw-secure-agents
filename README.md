# NemoClaw Agents — AI Digest + Financial Research

> Two production-grade AI research agents running inside NVIDIA NemoClaw's
> security sandbox. Built with Nemotron-3-nano:30b. Fully local. Zero cloud cost.

[![NemoClaw](https://img.shields.io/badge/NemoClaw-alpha-orange)](https://github.com/NVIDIA/NemoClaw)
[![Model](https://img.shields.io/badge/model-nemotron--3--nano%3A30b-blue)](https://build.nvidia.com)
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
graph TB
    subgraph SANDBOX["🔒 NemoClaw Sandbox"]
        subgraph A1["Agent 1 — AI Digest"]
            FETCHER["Data Fetcher"] --> DIGEST["Digest Generator"]
        end
        subgraph A2["Agent 2 — Financial Research"]
            FINDATA["Financial Data Layer"] --> BRIEFS["Research Brief Generator"]
        end
        ORCH["Agent 3 — Orchestrator"]
        NEMOTRON["🧠 Nemotron-3-nano:30b"]
    end
    ARXIV["arXiv"] --> FETCHER
    GITHUB["GitHub"] --> FETCHER
    HF["HuggingFace"] --> FETCHER
    REDDIT["Reddit"] --> FETCHER
    ALPHA["Alpha Vantage"] --> FINDATA
    FINNHUB["Finnhub"] --> FINDATA
    SEC["SEC EDGAR"] --> FINDATA
    TWITTER["twitter.com"] -.->|"⛔ DENIED"| SANDBOX
    YAHOO["finance.yahoo.com"] -.->|"⛔ DENIED"| SANDBOX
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
