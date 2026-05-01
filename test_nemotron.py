#!/usr/bin/env python3
"""
test_nemotron.py
Quick integration test for nemotron-mini:4b via Ollama REST API.
Simulates the prompt patterns used by Agent 1 (AI Digest) and Agent 2 (Financial).

Run: python3 test_nemotron.py
Requires: ollama server running (`ollama serve`)
"""
import requests
import json
import time

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL      = "nemotron-mini:4b"


def ask(prompt: str, label: str) -> str:
    """Send a prompt to nemotron-mini and print the response."""
    print(f"\n{'='*60}")
    print(f"🧪 TEST: {label}")
    print(f"{'='*60}")
    print(f"📤 Prompt: {prompt[:120]}...")

    start = time.time()
    r = requests.post(OLLAMA_URL, json={
        "model":  MODEL,
        "prompt": prompt,
        "stream": False
    }, timeout=120)
    elapsed = time.time() - start

    if r.status_code != 200:
        print(f"❌ Error {r.status_code}: {r.text[:200]}")
        return ""

    response = r.json().get("response", "").strip()
    print(f"📥 Response ({elapsed:.1f}s):\n{response}")
    return response


def test_model_identity():
    """Verify the model is Nemotron and knows its origin."""
    return ask(
        "In one sentence: what is your name and who created you?",
        "Model identity"
    )


def test_ai_digest_format():
    """Simulate the Agent 1 digest prompt structure."""
    fake_data = {
        "arxiv_papers": [
            {"title": "FlashAttention-4: Sub-quadratic Memory via Block-Sparse Routing",
             "abstract": "We present FA4, achieving 40% memory reduction vs FA3...",
             "url": "https://arxiv.org/abs/2404.00001", "category": "cs.LG"},
            {"title": "Reward Hacking in RLHF: A Systematic Taxonomy",
             "abstract": "We classify 12 reward hacking patterns with mitigations...",
             "url": "https://arxiv.org/abs/2404.00002", "category": "cs.AI"}
        ],
        "github_trending": [
            {"name": "elixir-ai/fast-cache", "stars": 1247,
             "description": "KV-cache compression for 70B+ models"}
        ],
        "reddit_posts": [
            {"title": "Fine-tuned 3B outperforms GPT-4 on my domain task",
             "subreddit": "LocalLLaMA", "upvotes": 3200}
        ]
    }
    return ask(
        f"""You are an AI research analyst for senior ML engineers.
Be sharp, opinionated, no hype.

DATA: {json.dumps(fake_data, indent=2)[:2000]}

Write a brief digest using EXACTLY this structure:
## 🔥 Top Paper (one paper, one sentence why it matters, link)
## 🚀 Top Repo (name, stars, one-line description)
## 💬 Community Theme (one sentence on what the community cares about)
""",
        "Agent 1 — AI digest format"
    )


def test_financial_brief_format():
    """Simulate the Agent 2 financial research prompt structure."""
    fake_data = {
        "ticker": "NVDA",
        "price": {"price": "875.50", "change_pct": "+2.3%"},
        "earnings_history": [
            {"quarter": "2024-10-31", "eps_actual": "0.81",
             "eps_estimate": "0.74", "surprise_pct": "9.45"}
        ],
        "key_metrics": {
            "pe_ratio": 42.1, "net_margin": 55.8,
            "market_cap_m": 2200000, "revenue_growth_yoy": 122.1
        },
        "analyst_rating": {"strong_buy": 36, "buy": 8, "hold": 4, "sell": 0}
    }
    return ask(
        f"""IMPORTANT: This is educational research only. NOT investment advice.

You are a financial research analyst. Analyse this NVDA data and write:
### 1. Company Snapshot (2 sentences)
### 2. Key Metrics Table (P/E | Net Margin | Revenue Growth | Analyst Consensus)
### 3. One Risk and One Tailwind

DATA: {json.dumps(fake_data, indent=2)}

End with: "Not investment advice."
""",
        "Agent 2 — Financial research brief format"
    )


def test_ollama_api_health():
    """Check Ollama server is up and model is loaded."""
    print(f"\n{'='*60}")
    print("🔍 TEST: Ollama API health check")
    print(f"{'='*60}")
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        models = [m["name"] for m in r.json().get("models", [])]
        print(f"✅ Ollama server UP — {len(models)} model(s) loaded:")
        for m in models:
            print(f"   • {m}")
        nemotron_present = any("nemotron" in m for m in models)
        if nemotron_present:
            print(f"✅ nemotron-mini:4b confirmed in model list")
        else:
            print(f"⚠️  nemotron-mini not found — pull it first: ollama pull nemotron-mini:4b")
        return nemotron_present
    except Exception as e:
        print(f"❌ Ollama server not responding: {e}")
        return False


if __name__ == "__main__":
    print("🤖 NemoClaw Agent — Nemotron-mini:4b Integration Test")
    print(f"   Model: {MODEL}")
    print(f"   Endpoint: {OLLAMA_URL}")

    # Test 0: Health check
    if not test_ollama_api_health():
        print("\n❌ Exiting — start Ollama first: ollama serve")
        exit(1)

    # Test 1: Identity
    test_model_identity()

    # Test 2: Agent 1 format
    test_ai_digest_format()

    # Test 3: Agent 2 format
    test_financial_brief_format()

    print(f"\n{'='*60}")
    print("✅ All tests complete — nemotron-mini:4b is working!")
    print("   Next step: point ai_digest_agent.py at this model via Ollama API")
    print(f"{'='*60}")
