"""CompetitorIQ — competitors.py
Two ways in, one engine:
- AI suggest: LLM suggests top 3 competitors (name + website + reason)
- Manual: user types 1-3 competitors themselves
User confirms / edits before any crawling happens.
"""
import json

import requests

from llm import call_llm
from models import Competitor, CompetitorList


def suggest_competitors(company_name: str, company_summary: str) -> tuple[list[Competitor], dict]:
    """LLM call (JSON mode) — suggest top 3 direct competitors."""
    messages = [
        {"role": "system", "content": "You suggest direct competitors for a company. Return JSON only. Only name real, well-known companies. If you are unsure of a website, give your best guess — it will be checked."},
        {"role": "user", "content": (
            f"Company: {company_name}\nSummary: {company_summary[:2000]}\n\n"
            "List its top 3 direct competitors.\n"
            'Return JSON: {"competitors": [{"name": "...", "website": "https://...", "reason": "..."}]}'
        )},
    ]
    text, usage = call_llm(messages, response_format={"type": "json_object"})
    try:
        data = json.loads(text)
        return CompetitorList(**data).competitors, usage
    except Exception:
        return [], usage


def validate_url(url: str, timeout: int = 8) -> tuple[bool, str]:
    """
    Quick load-check before crawling.
    Tries the URL as given, then with https://www. added.
    Returns (ok, corrected_url). LLM domains are often slightly wrong.
    """
    if not url.startswith("http"):
        url = "https://" + url
    candidates = [url]
    if "://www." not in url:
        candidates.append(url.replace("://", "://www.", 1))
    for cand in candidates:
        try:
            r = requests.head(cand, timeout=timeout, allow_redirects=True,
                              headers={"User-Agent": "CompetitorIQ/1.0"})
            if r.status_code < 400:
                return True, cand
        except Exception:
            continue
    return False, url


def get_competitors(mode: str, company_name: str = "", company_summary: str = "",
                    manual: list[dict] | None = None) -> tuple[list[Competitor], dict]:
    """
    Main wrapper. mode = "ai" or "manual".
    Returns a list of up to 3 Competitor objects.
    """
    if mode == "manual":
        out = []
        for item in (manual or [])[:3]:
            if item.get("website"):
                out.append(Competitor(
                    name=item.get("name") or item["website"],
                    website=item["website"],
                    reason="Entered manually",
                ))
        return out, {"prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0}
    return suggest_competitors(company_name, company_summary)
