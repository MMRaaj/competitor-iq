"""CompetitorIQ — brochure.py

Brochure generator.
Call 1 picks relevant links (JSON mode).
Call 2 writes the brochure in Markdown.
"""
import json

from llm import call_llm


def pick_relevant_links(links: list[str], company_name: str = "") -> tuple[list[str], dict]:
    """Call 1 — LLM picks only relevant links (About, Products, Careers)."""
    messages = [
        {"role": "system", "content": "You pick the most relevant website links for a company brochure. Return JSON only."},
        {"role": "user", "content": (
            f"Company: {company_name}\n"
            "From these links, pick up to 5 that would help write a marketing brochure "
            "(About, Products, Services, Menu, Careers). Ignore legal, privacy, login, "
            "cart, checkout, and shop/buy links.\n"
            f"Links:\n" + "\n".join(links[:40]) + "\n\n"
            'Return JSON: {"links": ["url1", "url2"]}'
        )},
    ]
    text, usage = call_llm(messages, response_format={"type": "json_object"})
    try:
        return json.loads(text).get("links", []), usage
    except Exception:
        return links[:5], usage


def generate_brochure(company_name: str, website_text: str,
                      relevant_text: str = "") -> tuple[str, dict]:
    """Call 2 — write a persuasive marketing brochure in Markdown."""
    content = website_text[:8000]
    if relevant_text:
        content += "\n\n--- Extra pages ---\n" + relevant_text[:6000]
    messages = [
        {"role": "system", "content": "You write beautiful, persuasive marketing brochures for companies. Use Markdown. Start with a single '# ' headline, use '## ' for section headings, and include what makes them special, their services, why choose them, and a call to action. Do not invent facts not in the text."},
        {"role": "user", "content": f"Write a brochure for {company_name} based on this website text:\n\n{content}"},
    ]
    text, usage = call_llm(messages)
    text = text.strip()
    if not text.startswith("# "):
        text = f"# {company_name}\n\n{text}"
    return text, usage

