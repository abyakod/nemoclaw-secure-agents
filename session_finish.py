import json
import os
import requests
from datetime import datetime

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
MODEL = "nemotron-mini:4b"

def ollama_generate(prompt: str, model: str = MODEL):
    r = requests.post(f"{OLLAMA_URL}/api/generate", json={"model": model, "prompt": prompt, "stream": False}, timeout=180)
    return r.json().get("response", "").strip()

# Mock digest from previous run to save time
digest = "In the world of AI, Hugging Face is leading a charge with its models like SkillClaw and Aligning Textual Numerals in Text-to-Video Diffusion Models. These models demonstrate impressive advancements in aligning text and visual data, setting new standards for multimodal tasks. Practitioners should pay close attention to these developments as they could pave the way for more efficient AI systems that can interpret and generate content across different modalities. A concrete recommendation would be to start experimenting with these models right away."

detected_tickers = ["NVDA"]

print("💰 Running Agent 2...")
financial_prompt = f"Write a 3-sentence investment signal summary for NVDA based on AI trends: {digest[:200]}"
brief = ollama_generate(financial_prompt)
print(f"Agent 2 DONE: {brief}")

print("🎯 Running Agent 3...")
orch_prompt = f"Summarize in 2 sentences: AI Research: {digest[:200]} | Financial: {brief[:200]}"
summary = ollama_generate(orch_prompt)
print(f"Agent 3 DONE: {summary}")

os.makedirs("agent3_combined/sample_output", exist_ok=True)
with open("agent3_combined/sample_output/orchestrator_final.md", "w") as f:
    f.write(summary)
