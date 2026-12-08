"""CompetitorIQ — app.py
Streamlit UI. Run with:  streamlit run app.py
"""
import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from brochure import generate_brochure, pick_relevant_links
from comparison import build_comparison_table, generate_comparison_summary
from competitors import (
    KEEP_COUNT,
    get_competitors,
    is_matching_profile,
    is_usable_text,
    validate_url,
)
from crawler import crawl_website, get_website_content
from llm import extract_company_profile, summarize_company
from models import CompanyProfile
from utils import export_markdown, slugify, total_cost

st.set_page_config(page_title="CompetitorIQ — AI Company Intelligence", page_icon="🌿")
st.title("🌿 CompetitorIQ")
st.write("Paste a company website. Get a brochure, a structured profile, and a competitor comparison — in under a minute.")

# --- Step 1: URL -----------------------------------------------------------
url = st.text_input("Company website URL", placeholder="https://www.starbucks.com")
max_pages = st.slider("Pages to crawl", 3, 20, 10)

if st.button("Analyze company", type="primary") and url:
    if not os.environ.get("OPENAI_API_KEY"):
        st.error("Set OPENAI_API_KEY in a .env file first. See .env.example.")
        st.stop()

    usages = []
    st.session_state.pop("suggested", None)
    with st.spinner("Crawling the website…"):
        pages = crawl_website(url, max_pages=max_pages)
        if not pages:
            st.error("Could not crawl this site — it may block bots (try a smaller site first).")
            st.stop()
        website_text = get_website_content(url, max_pages=max_pages) if False else "\n\n".join(
            f"--- Page: {p['title']} ({p['url']}) ---\n{p['text']}" for p in pages
        )
        if len(website_text) < 200:
            st.error(
                f"Crawled only {len(website_text):,} characters — not enough readable text "
                "to analyse this site. It may block bots. Try a smaller site first."
            )
            st.stop()
        st.session_state["pages"] = pages
        st.session_state["website_text"] = website_text
        st.success(f"Crawled {len(pages)} pages, {len(website_text):,} characters.")

    with st.spinner("Understanding the company…"):
        summary, u1 = summarize_company(website_text)
        usages.append(u1)
        profile, u2 = extract_company_profile(website_text)
        usages.append(u2)
        st.session_state["summary"] = summary
        st.session_state["profile"] = profile
        st.session_state["usages"] = usages

    with st.spinner("Writing the brochure…"):
        links = [p["url"] for p in pages]
        relevant, u3 = pick_relevant_links(links, profile.name)
        usages.append(u3)
        relevant_text = "\n".join(
            p["text"] for p in pages if p["url"] in relevant
        )
        brochure, u4 = generate_brochure(profile.name, website_text, relevant_text)
        usages.append(u4)
        st.session_state["brochure"] = brochure
        st.session_state["usages"] = usages

    st.subheader("Summary")
    st.write(summary)
    st.subheader("Company profile")
    st.json(profile.model_dump())
    st.subheader("Brochure")
    st.markdown(brochure)

    costs = total_cost(usages)
    st.caption(f"So far: {costs['prompt_tokens'] + costs['completion_tokens']:,} tokens • ${costs['cost_usd']:.4f}")

# --- Step 2: Competitors ---------------------------------------------------
if "profile" in st.session_state:
    st.divider()
    st.subheader("Compare with competitors")
    mode = st.radio("How do you want to pick competitors?",
                    ["Let AI suggest them", "I'll enter them myself"])

    competitors = []
    if mode == "Let AI suggest them":
        if st.button("Suggest competitors"):
            suggested, u = get_competitors(
                "ai",
                st.session_state["profile"].name,
                st.session_state["summary"],
            )
            st.session_state["suggested"] = suggested
            st.session_state.setdefault("usages", []).append(u)
        for i, comp in enumerate(st.session_state.get("suggested", [])):
            col1, col2 = st.columns([1, 3])
            with col1:
                st.checkbox(comp.name, value=True, key=f"chk_{i}")
            with col2:
                st.markdown(f"[{comp.website}]({comp.website}) — {comp.reason}")
                ok, fixed = validate_url(comp.website)
                st.caption("✅ Link loads" if ok else f"⚠️ Link didn't load — check it: {fixed}")
            competitors.append(comp)
    else:
        for i in range(3):
            name = st.text_input(f"Competitor {i+1} name", key=f"mname_{i}")
            site = st.text_input(f"Competitor {i+1} website", key=f"msite_{i}")
            if site:
                competitors.append({"name": name, "website": site})

    if st.button("Compare competitors") and competitors:
        # Normalize manual entries to Competitor objects
        from models import Competitor
        comp_objs = []
        for c in competitors:
            if isinstance(c, dict):
                if c.get("website"):
                    comp_objs.append(Competitor(name=c.get("name") or c["website"],
                                                website=c["website"], reason="Entered manually"))
            else:
                comp_objs.append(c)

        usages = st.session_state.get("usages", [])
        all_companies: list[tuple[str, CompanyProfile]] = [
            (st.session_state["profile"].name, st.session_state["profile"])
        ]
        main_industry = st.session_state["profile"].industry
        skipped: list[str] = []
        with st.spinner("Crawling competitors…"):
            for comp in comp_objs:
                if len(all_companies) - 1 >= KEEP_COUNT:
                    skipped.append(f"{comp.name} — already have {KEEP_COUNT} verified competitors")
                    continue
                ok, fixed = validate_url(comp.website)
                if not ok:
                    skipped.append(f"{comp.name} — website didn't load: {comp.website}")
                    continue
                text = get_website_content(fixed, max_pages=5)
                if not is_usable_text(text):
                    skipped.append(f"{comp.name} — almost no readable text, or a parked-domain page (bot-protected site?).")
                    continue
                prof, u = extract_company_profile(text)
                usages.append(u)
                if mode == "Let AI suggest them" and not is_matching_profile(prof, main_industry):
                    skipped.append(f"{comp.name} — website is about {prof.industry}, not {main_industry}")
                    continue
                all_companies.append((comp.name, prof))

        for reason in skipped:
            st.warning(f"Skipping {reason}")
        if len(all_companies) < 2:
            st.error("No competitors could be verified — all suggested sites were skipped. Try manual entry instead.")
            st.stop()
        st.caption(f"Kept {len(all_companies) - 1} of {len(comp_objs)} competitors in the comparison.")

        table = build_comparison_table(all_companies)
        insight, u = generate_comparison_summary(all_companies)
        usages.append(u)
        st.session_state["usages"] = usages

        st.subheader("Comparison")
        st.markdown(table)
        st.write(insight)

        costs = total_cost(usages)
        st.caption(f"Total report: {costs['prompt_tokens'] + costs['completion_tokens']:,} tokens • ${costs['cost_usd']:.4f}")

        report = export_markdown(
            st.session_state["profile"].name,
            st.session_state["summary"],
            st.session_state["brochure"],
            table, insight,
        )
        st.download_button("Download report (.md)", report,
                           file_name=f"{slugify(st.session_state['profile'].name)}-competitor-iq-report.md")
