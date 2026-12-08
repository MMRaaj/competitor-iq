# 🌿 CompetitorIQ — AI Company Intelligence Agent

Paste any company website URL. CompetitorIQ crawls the whole site, understands the business, generates a marketing brochure, extracts structured company data, and compares it with up to 3 competitors — in under 60 seconds.

Built on Udemy AI Engineer Core Track, Week 1 (Days 1–5) + web scraping.

## Demo
Live app: https://competitor-iq-mmraaj.streamlit.app/

Try: `starbucks.com` → compare with Dunkin' and Peet's (AI-suggested), or enter competitors manually for a local business.

## Quick start

```bash
# 1. Clone / download this folder, open it in Grok Build (Cursor)
# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install
pip install -r requirements.txt

# 4. Add your OpenAI key
cp .env.example .env
# edit .env and paste your key: OPENAI_API_KEY=sk-...

# 5. Run
streamlit run app.py
```

Open http://localhost:8501 in your browser.

## How it works

1. **Crawler** (`crawler.py`) — crawls up to 20 pages, respects robots.txt, strips menus/ads, dedupes URLs (trailing `/`), skips legal/privacy pages, fixes encoding, detects block pages.
2. **LLM core** (`llm.py`) — summarizer (Day 1) + structured profile via Pydantic + tiktoken cost tracking. Model: `gpt-4o-mini`. Profile keys come from the `CompanyProfile` model itself, so the prompt and the model cannot drift apart.
3. **Brochure** (`brochure.py`) — Day 5, 2 calls: pick relevant links (JSON), then write the brochure.
4. **Competitors** (`competitors.py`) — AI suggests the top 5 direct competitors (name + website + reason), or you enter up to 3 manually. Websites are shown as clickable links and load-checked before crawling.
5. **Comparison** (`comparison.py`) — side-by-side table + LLM insight.
6. **App** (`app.py`) — Streamlit UI, download the report as Markdown.

## Verification

The app does not present LLM memory as site analysis.

- **Empty crawls fail.** If a site returns less than 200 characters of readable text, the app stops with an error and does not produce a summary, profile, or brochure.
- **Competitors are verified, then kept.** The app tries the 5 suggested competitors in order, and keeps the first 3 that pass: the website loads, the crawled text is at least 200 characters and is not a parked-domain page, and the extracted profile has a real name and is not a domain-registration business. If all 5 pass, only the first 3 are kept. Skipped competitors are shown with a reason.
- **Manual competitors** use the same text check, but not the industry check, as the user entered them knowingly.

## Cost
Hosting: $0 on Streamlit Community Cloud (free tier).
LLM: ~$0.001–$0.003 per full report with gpt-4o-mini in the Dec 8 live test. Cost is shown on screen.

Note: the deployed app uses the owner's OpenAI key, so every report run by a visitor costs the owner. Set a monthly spending limit in the OpenAI dashboard before sharing the link widely.

## Tested (Dec 8, 2026 — live app, 5 new companies)
- Works well: Chipotle (5 pages, 7,703 chars, correct summary/profile/brochure), Integrity Dance Arts (1 page, 35,400 chars, specific pricing, address, and phone)
- Blocked: Dunkin', Dutch Bros — "Could not crawl this site — it may block bots"
- Domino's crawled only 41 characters, and now fails the 200-character check instead of producing a report from memory
- Competitor comparison is degraded when suggested sites block bots: Chipotle had 0 of 3 competitors verifiable in the Dec 8 test, which is why the app now suggests 5 and keeps the first 3 verified
- Wrong-entity check: Dance 101 resolves to a parked domain-for-sale page, and is now rejected in verification

## Known limits (tested Dec 6, 2026 — 10 big companies, 5 pages each)
- Works well: Starbucks, Microsoft, Nike, Coca-Cola
- Blocked / robots.txt: Google, Netflix, Tesla, McDonald's, Amazon (block page), BMW (timeout / Akamai)
- Big protected sites need a Playwright fallback — see `crawler.py` notes.

## Files
```
app.py            Streamlit UI
crawler.py        Web crawler
llm.py            OpenAI wrapper, summarizer, profile extractor
brochure.py       Day 5 brochure generator
competitors.py    AI suggest (top 5, keep top 3 verified) + manual entry + URL validation
comparison.py     Comparison table + insight
models.py         Pydantic models
utils.py          Markdown export + cost totals
requirements.txt
crawler.ipynb     Crawler tests only
llm.ipynb         LLM tests only
brochure.ipynb    Brochure tests only
competitors.ipynb Competitor tests only
comparison.ipynb  Comparison tests only
```

## Resume bullet
> Built CompetitorIQ, an end-to-end LLM agent that crawls company websites and generates structured company profiles, brochures, and competitor comparisons in under 60 seconds. Built with Python, BeautifulSoup, OpenAI, and Streamlit; deployed on Streamlit Community Cloud at https://competitor-iq-mmraaj.streamlit.app/. Reduced manual company research from ~2 hours to under 1 minute per company.
