"""CompetitorIQ — utils.py
Export + cost tracking.
"""
import re


def _demote_headings(text: str) -> str:
    """Demote a brochure headline by one level: # -> ##, ## -> ###.

    The brochure starts with its own '# ' headline. In the full
    report that headline must be a section heading, not a second
    document title, so demote it. '### ' subsections are left
    as they are, so the report does not skip a heading level.
    """
    text = re.sub(r"^## ", "### ", text, flags=re.MULTILINE)
    text = re.sub(r"^# ", "## ", text, flags=re.MULTILINE)
    return text


def export_markdown(title: str, summary: str, brochure: str,
                    comparison_table: str = "", comparison_summary: str = "") -> str:
    """Build the full report as one Markdown string."""
    parts = [f"# {title}\n", f"## Summary\n\n{summary}\n",
             f"## Brochure\n\n{_demote_headings(brochure)}\n"]
    if comparison_table:
        parts.append(f"## Competitor Comparison\n\n{comparison_table}\n")
    if comparison_summary:
        parts.append(f"### What this means\n\n{comparison_summary}\n")
    return "\n".join(parts)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "report"


def total_cost(usages: list[dict]) -> dict:
    """Sum token / cost across all LLM calls in one report."""
    return {
        "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usages),
        "completion_tokens": sum(u.get("completion_tokens", 0) for u in usages),
        "cost_usd": sum(u.get("cost_usd", 0.0) for u in usages),
    }
