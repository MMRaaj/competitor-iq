# 🌿 CompetitorIQ — AI Company Intelligence Agent

Paste any company website URL. CompetitorIQ crawls the whole site, understands the business, generates a marketing brochure, extracts structured company data, and compares it with up to 3 competitors — in under 60 seconds.

Built on Udemy AI Engineer Core Track, Week 1 (Days 1–5) + web scraping.

## Demo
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
2. **LLM core** (`llm.py`) — summarizer (Day 1) + structured profile via Pydantic + tiktoken cost tracking. Model: `gpt-4o-mini`.
3. **Brochure** (`brochure.py`) — Day 5, 2 calls: pick relevant links (JSON), then write the brochure.
4. **Competitors** (`competitors.py`) — AI suggests top 3 (name + website + reason), or you enter them manually. Websites are shown as clickable links and load-checked before crawling.
5. **Comparison** (`comparison.py`) — side-by-side table + LLM insight.
6. **App** (`app.py`) — Streamlit UI, download the report as Markdown.

## Cost
Hosting: $0 on Streamlit Community Cloud / Hugging Face Spaces (free tier).
LLM: ~$0.01–$0.03 per full report with gpt-4o-mini. Cost is shown on screen.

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
competitors.py    AI suggest + manual entry + URL validation
comparison.py     Comparison table + insight
models.py         Pydantic models
utils.py          Markdown export + cost totals
requirements.txt
```

## Resume bullet
> Built CompetitorIQ, an end-to-end LLM agent that crawls company websites and generates structured company profiles, brochures, and competitor comparisons in under 60 seconds. Built with Python, BeautifulSoup, OpenAI, and Streamlit; deployed on Hugging Face Spaces. Reduced manual company research from ~2 hours to under 1 minute per company.
