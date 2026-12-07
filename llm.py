"""CompetitorIQ — llm.py

Single wrapper for all OpenAI calls, with token and cost tracking.
Model: gpt-4o-mini.
"""
import json
import os

import tiktoken
from openai import OpenAI

from models import CompanyProfile

MODEL = "gpt-4o-mini"

PRICE_IN_PER_1M = 0.15
PRICE_OUT_PER_1M = 0.60

_client = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
    return _client


def count_tokens(text: str, encoding: str = "o200k_base") -> int:
    """Count tokens in text using tiktoken."""
    enc = tiktoken.get_encoding(encoding)
    return len(enc.encode(text))


def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate USD cost for a call from token counts."""
    return (prompt_tokens * PRICE_IN_PER_1M / 1_000_000
            + completion_tokens * PRICE_OUT_PER_1M / 1_000_000)


def call_llm(messages: list[dict], model: str = MODEL,
             response_format: dict | None = None) -> tuple[str, dict]:
    """Call the LLM once.

    Returns (text, usage), where usage contains prompt_tokens,
    completion_tokens, and cost_usd.
    """
    client = get_client()
    kwargs = {"model": model, "messages": messages}
    if response_format:
        kwargs["response_format"] = response_format
    resp = client.chat.completions.create(**kwargs)
    text = resp.choices[0].message.content or ""
    usage = {
        "prompt_tokens": resp.usage.prompt_tokens,
        "completion_tokens": resp.usage.completion_tokens,
        "cost_usd": estimate_cost(resp.usage.prompt_tokens,
                                  resp.usage.completion_tokens),
    }
    return text, usage


def summarize_company(website_text: str) -> tuple[str, dict]:
    """Summarize a company in 5-8 sentences from its website text."""
    messages = [
        {"role": "system", "content": "You summarize company websites clearly and factually. No marketing fluff."},
        {"role": "user", "content": f"Summarize this company in 5-8 sentences. What do they sell, to whom, and what makes them notable?\n\n{website_text[:12000]}"},
    ]
    return call_llm(messages)


def extract_company_profile(website_text: str) -> tuple[CompanyProfile, dict]:
    """Extract a structured company profile from website text."""
    keys = list(CompanyProfile.model_fields.keys())
    keys_str = ", ".join(keys)
    messages = [
        {"role": "system", "content": f"You extract structured company information from website text. Return JSON only, using exactly these keys: {keys_str}. Do not rename the keys."},
        {"role": "user", "content": (
            "Extract a company profile from this website text. "
            f"Return JSON with exactly these keys, in this order: {keys}.\n"
            '{"name": "...", "industry": "...", "services": ["...", "..."], '
            '"target_customer": "...", "pricing": "...", "usp": "...", "tone": "..."}\n'
            "Use the key 'name', not 'company_name'. "
            "If pricing is not stated, use 'Not stated on website'.\n\n"
            f"{website_text[:12000]}"
        )},
    ]
    text, usage = call_llm(
        messages,
        response_format={"type": "json_object"},
    )
    data = json.loads(text)
    return CompanyProfile(**data), usage
