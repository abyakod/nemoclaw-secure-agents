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
    try:
        r = requests.get(
            "https://paperswithcode.com/api/v1/papers/",
            params={"ordering": "-published", "items_per_page": 15},
            timeout=10
        )
        if r.status_code != 200:
            print(f"  ⚠️  Papers With Code failed (Status {r.status_code})")
            return []
        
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
    except Exception as e:
        print(f"  ⚠️  Papers With Code exception: {e}")
        return []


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
