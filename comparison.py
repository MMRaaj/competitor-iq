"""CompetitorIQ — comparison.py
Build a side-by-side comparison from structured profiles,
plus a short LLM insight.
"""
from llm import call_llm
from models import CompanyProfile


def build_comparison_table(companies: list[tuple[str, CompanyProfile]]) -> str:
    """Return a Markdown table: rows = companies, columns = key fields."""
    header = "| Company | Industry | Services | Target customer | Pricing | USP |\n|---|---|---|---|---|---|\n"
    rows = []
    for name, p in companies:
        services = ", ".join(p.services[:4]) if p.services else "—"
        rows.append(
            f"| {name} | {p.industry} | {services} | {p.target_customer} | "
            f"{p.pricing} | {p.usp} |"
        )
    return header + "\n".join(rows)


def generate_comparison_summary(companies: list[tuple[str, CompanyProfile]]) -> tuple[str, dict]:
    """LLM call — 2-3 sentence insight: who is strongest where, what gaps exist."""
    desc = "\n".join(
        f"- {name}: {p.industry}; services: {', '.join(p.services[:5])}; "
        f"customer: {p.target_customer}; pricing: {p.pricing}; USP: {p.usp}"
        for name, p in companies
    )
    messages = [
        {"role": "system", "content": "You are a business analyst. Be specific and honest, based only on the data given."},
        {"role": "user", "content": f"Compare these companies in 2-3 sentences. Who is strongest where, and what could the first company learn?\n\n{desc}"},
    ]
    return call_llm(messages)
