"""CompetitorIQ — competitors.py

Two ways in, one engine:
- AI suggest: LLM suggests top 5 competitors (name + website + reason).
  The app then verifies each one by crawling it, and keeps the
  first 3 that pass. Suggesting 5 to keep 3 means a site that
  blocks bots, or turns out to be the wrong business, does not
  leave the comparison empty.
- Manual: user types up to 3 competitors themselves.
User confirms / edits before any crawling happens.
"""
import json

import requests

from llm import call_llm
from models import Competitor, CompetitorList

SUGGEST_COUNT = 5
KEEP_COUNT = 3
MIN_TEXT_CHARS = 200

PARKED_PAGE_PHRASES = (
    "domain for sale",
    "buy this domain",
    "domain registration",
    "parked domain",
    "this domain is for sale",
    "domain is parked",
)

WRONG_INDUSTRY_WORDS = (
    "domain registration",
    "domain parking",
    "domain for sale",
)


def suggest_competitors(company_name: str, company_summary: str,
                        count: int = SUGGEST_COUNT) -> tuple[list[Competitor], dict]:
    """LLM call (JSON mode) — suggest direct competitors."""
    messages = [
        {"role": "system", "content": "You suggest direct competitors for a company. Return JSON only. Only name real, well-known companies. If you are unsure of a website, give your best guess — it will be checked."},
        {"role": "user", "content": (
            f"Company: {company_name}\nSummary: {company_summary[:2000]}\n\n"
            f"List its top {count} direct competitors.\n"
            'Return JSON: {"competitors": [{"name": "...", "website": "https://...", "reason": "..."}]}'
        )},
    ]
    text, usage = call_llm(messages, response_format={"type": "json_object"})
    try:
        data = json.loads(text)
        return CompetitorList(**data).competitors[:count], usage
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


def is_usable_text(text: str) -> bool:
    """True if crawled text is long enough, and not a parked-domain page."""
    if len(text) < MIN_TEXT_CHARS:
        return False
    low = text.lower()
    return not any(phrase in low for phrase in PARKED_PAGE_PHRASES)


def is_matching_profile(profile, main_industry: str = "") -> bool:
    """True if a competitor profile looks like the business it claims to be.

    Rejects a profile with no name, and a profile whose industry is
    a domain / parking business, for example Dance 101 resolving to
    a domain-for-sale page. It does not require the industries to
    match exactly, so an indirect competitor is still kept.
    """
    if not profile or profile.name in ("", "Unknown"):
        return False
    industry = (profile.industry or "").lower()
    return not any(word in industry for word in WRONG_INDUSTRY_WORDS)


def get_competitors(mode: str, company_name: str = "", company_summary: str = "",
                    manual: list[dict] | None = None) -> tuple[list[Competitor], dict]:
    """
    Main wrapper. mode = "ai" or "manual".
    AI returns up to 5 suggested competitors; the app keeps the
    first 3 that pass verification. Manual returns up to 3.
    """
    if mode == "manual":
        out = []
        for item in (manual or [])[:KEEP_COUNT]:
            if item.get("website"):
                out.append(Competitor(
                    name=item.get("name") or item["website"],
                    website=item["website"],
                    reason="Entered manually",
                ))
        return out, {"prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0}
    return suggest_competitors(company_name, company_summary, count=SUGGEST_COUNT)
