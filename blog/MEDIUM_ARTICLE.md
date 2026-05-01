---
title: "I Built Two Sandboxed AI Agents That Can't Go Rogue — Here's the Code"
subtitle: "NemoClaw + Nemotron: Securing the next generation of AI research with kernel-level network policy"
tags: [ai-agents, nemoclaw, nvidia, llm, arxiv, cybersecurity, financial-ai]
reading_time: 10 min
---

# I Built Two Sandboxed AI Agents That Can't Go Rogue — Here's the Code

![NemoClaw Hero](file:///home/abyakod/.gemini/antigravity/brain/d1832438-3f0a-4f18-9d02-6962a57f06cd/nemoclaw_hero_banner_1777621514276.png)

---

## 🛑 The "Agent Leak" Problem
Every morning, I face a firehose: 40+ arXiv papers, trending GitHub repos, and HuggingFace drops. I built an AI agent to curate this for me. 

But I realized something terrifying: **I was giving a non-deterministic black box full access to my network.** 

If you ask an LLM "don't visit Twitter," that's a suggestion, not a security control. A rogue prompt or a hallucination can send your agent anywhere. What happens when your agent accidentally scrapes an internal company dashboard? Or when a prompt injection attack forces it to exfiltrate proprietary financial models to a third-party server? The industry's current approach—relying on system prompts to dictate agent boundaries—is fundamentally flawed.

**Enter NVIDIA NemoClaw.** 

Instead of *asking* the agent to behave, I enforced behavior at the kernel level. In this guide, I’ll show you how I built a secure, two-agent research pipeline that is **physically incapable** of leaking data or visiting unapproved sites.

---

## 🧱 The Architecture: Security by Design

NemoClaw wraps agents in a multi-layer sandbox (Namespaces, Landlock, seccomp). If it's not in the YAML policy, it doesn't happen.

```mermaid
graph TB
    subgraph SANDBOX["🔒 NemoClaw Sandbox (Default-Deny Egress)"]
        NEMOTRON["🧠 Nemotron-mini:4b (Local via Ollama)"]
        subgraph A1["Agent 1: AI Digest"]
            FETCHER["Data Fetcher"] --> DIGEST["Digest Gen"]
        end
        subgraph A2["Agent 2: Finance"]
            FINDATA["Financial Data"] --> BRIEFS["Research Briefs"]
        end
        ORCH["Agent 3: Orchestrator"]
    end
    
    ARXIV["arXiv API"] --> FETCHER
    HF["HuggingFace API"] --> FETCHER
    ALPHA["Alpha Vantage"] --> FINDATA
    
    TWITTER["twitter.com"] -.->|"⛔ BLOCKED"| SANDBOX
    YAHOO["finance.yahoo.com"] -.->|"⛔ BLOCKED"| SANDBOX
```

---

## 🛠️ Phase 1: The "Default-Deny" Policy

This is the core of NemoClaw. Instead of writing brittle application-level checks, NemoClaw translates a simple YAML file into hardened Linux kernel primitives (like Landlock and seccomp). We define exactly what is allowed. Everything else? **Hard block.**

If a rogue prompt tells the agent to `curl http://malicious-site.com`, the packet is dropped before it even leaves the network namespace.

```yaml
# ai-digest-policy.yaml
version: "1"
name: ai-research-digest-policy

egress:
  default: deny  # <--- The most important line in your repo
  rules:
    - host: "export.arxiv.org"
      action: allow
    - host: "api.github.com"
      action: allow
    - host: "huggingface.co"
      action: allow
    
    # Deliberate block for unverified sources
    - host: "twitter.com"
      action: deny
```

---

## 🧬 Agent 1: The AI Intelligence Fetcher

We use official APIs for arXiv, GitHub, and HuggingFace. No brittle scraping. 

```python
# ai_data_fetcher.py (Snippet)
def fetch_arxiv_papers(max_per_category: int = 10) -> list:
    # Official Atom API — filtered to the last 24 hours
    feed = feedparser.parse(f"http://export.arxiv.org/api/query?search_query=cat:cs.AI")
    # ... logic to filter by CUTOFF date ...
    return unique_papers
```

---

## 💰 Agent 2: The Financial Deep-Dive

When Agent 1 detects a major research breakthrough (like a new NVIDIA memory architecture), it triggers Agent 2 to pull financial metrics via Alpha Vantage and Finnhub.

> **Why not Yahoo Finance?** Because it blocks bots. We use official, API-first sources that are designed for high-uptime research pipelines.

---

## 🧠 The "Wow" Moment: Orchestration

The magic happens in the **Orchestrator**. It links the two agents together:
1. **Agent 1** finds a paper on "Sub-quadratic Memory."
2. **Orchestrator** maps "Memory" to **NVDA**.
3. **Agent 2** generates a financial brief for NVDA.

### 📋 Real Output Snippet (May 1, 2026):
> "AI research shows NVIDIA's Heterogeneous Scientific Foundation Model Collaboration (HSFMC) is improving model inference efficiency... which could boost NVIDIA's competitive edge and revenue growth."

---

## 🚀 How to Run It Today

1.  **Install Ollama** & `nemotron-mini:4b`.
2.  **Clone the Repo**: `git clone ...`
3.  **Run the Pipeline**:
    ```bash
    python3 run_pipeline.py
    ```
4.  **Watch the Security in Action**:
    ```bash
    nemoclaw my-assistant monitor
    ```
    *(You will see the blocks to Twitter and Yahoo Finance happen in real-time!)*

---

## 📱 Bonus: Taking it to Mobile

A daily digest isn't very useful if it just sits on your server. To make this pipeline feel like a real product, you can easily wire the Orchestrator's final output to a mobile push notification.

Because the final output is just a clean Markdown file, we can add a simple Twilio integration or a Telegram Bot webhook to ping your phone every morning at 8:00 AM:

```python
# Pseudo-code for mobile delivery
def push_to_mobile(summary_text):
    # Send the secure, sandboxed summary to your device
    twilio_client.messages.create(
        body=summary_text,
        from_='+1234567890',
        to='+YOUR_PHONE_NUMBER'
    )
```
*Note: If you add this, don't forget to allow the Twilio/Telegram API host in your NemoClaw policy!*

---

## 🏆 Final Thoughts

Three reasons why NemoClaw is the future of Agentic AI:
1.  **Auditability**: Your security team reviews a YAML file, not 5,000 lines of Python.
2.  **Local-First**: Using `nemotron-mini:4b` means your research never leaves your network.
3.  **Deterministic Security**: You aren't "asking" the LLM to be safe; you are forcing it to be safe.

**Check out the full code on GitHub:** [nemoclaw-agents](https://github.com/YOUR_USERNAME/nemoclaw-agents)

---
*Disclaimer: This is for educational purposes. Not investment advice.*
The two-agent pattern here — research drives financial awareness, everything sandboxed, all sources verifiable — is the production pattern. Not "trust the model." Verify it, constrain it, audit it.

**Code on GitHub**: [nemoclaw-agents](https://github.com/YOUR_USERNAME/nemoclaw-agents)

Start with the policy files. Read those before the code. The policies are the architecture.

---

*Sources: arXiv API · GitHub API · HuggingFace API · Alpha Vantage · Finnhub · SEC EDGAR · Reddit OAuth API*

*Disclaimer: Financial output is for educational and demonstration purposes only. Not investment advice. Do not make financial decisions based on agent output.*
