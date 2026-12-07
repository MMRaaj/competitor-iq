"""
CompetitorIQ — Day 1-2: Crawler
crawler.py

Crawls a company website (up to 20 pages), respects robots.txt,
removes menus/ads/nav, and returns clean text for the LLM.

Install:
    pip install requests beautifulsoup4
    # Only if you need JavaScript sites:
    # pip install playwright
    # playwright install chromium
"""

import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "CompetitorIQ/1.0 (student project; contact: your-email@example.com)"
}


# ---------------------------------------------------------------------------
# URL helpers — Fix 1: normalize URLs so duplicates don't waste a slot
# ---------------------------------------------------------------------------
def normalize_url(url: str) -> str:
    """
    Normalize a URL before comparing / storing it.
    - strips trailing '/' so starbucks.com/ == starbucks.com
    - drops the #fragment, so page#section == page
    - lowercases the domain (paths stay case-sensitive)
    """
    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    # Root path '/' -> '' so https://x.com and https://x.com/ match
    if path == "/":
        path = ""
    clean = parsed._replace(
        netloc=parsed.netloc.lower(),
        path=path,
        fragment="",
    )
    return clean.geturl()


# Pages that are almost never useful for a company profile / brochure.
# NOTE: /business is NOT in this list on purpose — see below.
# /business can hold franchising, B2B sales, partnerships, careers,
# investor info. Only the legal/privacy-type pages are skipped here.
SKIP_PATH_WORDS = (
    "privacy", "legal", "terms", "terms-of-use", "terms-of-service",
    "cookie", "cookies", "accessibility", "do-not-sell",
    "disclaimer", "copyright",
)


def is_skippable_url(url: str) -> bool:
    """True if a URL looks like a legal / privacy page we don't need."""
    path = urlparse(url).path.lower()
    if any(word in path for word in SKIP_PATH_WORDS):
        return True
    # Shop / buy / checkout links: they 403 a lot (Apple) and add no
    # company info for a brochure. Skip them in the crawl queue.
    if "/shop/goto" in path or "/buy" in path or "/checkout" in path or "/cart" in path:
        return True
    return False


BLOCK_PAGE_PHRASES = (
    "access restricted",
    "unauthorized ai agent",
    "are you a robot",
    "captcha",
    "verify you are human",
    "bot detection",
)


def is_block_page(text: str) -> bool:
    """True if the text looks like a block / captcha page, not real content."""
    low = text.lower()
    return any(phrase in low for phrase in BLOCK_PAGE_PHRASES)


# ---------------------------------------------------------------------------
# robots.txt
# ---------------------------------------------------------------------------
def is_allowed_by_robots(url: str) -> bool:
    """Check robots.txt before crawling a URL. Returns True if allowed."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(HEADERS["User-Agent"], url)
    except Exception:
        # If robots.txt can't be read, be polite and allow a single fetch.
        # The crawl loop still rate-limits itself (see crawl_website).
        return True


# ---------------------------------------------------------------------------
# Fetch one page
# ---------------------------------------------------------------------------
def fetch_page(url: str, timeout: int = 10) -> str | None:
    """
    Fetch one page with requests.
    Returns the HTML as a string, or None if it fails.
    Falls back to Playwright if the page needs JavaScript —
    uncomment the fallback block if you install Playwright.
    """
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout)
        response.raise_for_status()
        # Fix 3: encoding — requests sometimes guesses wrong (e.g. ISO-8859-1),
        # which turns brulée into brulÃ©e and ® into Â®.
        # apparent_encoding sniffs the actual encoding from the content.
        # Fall back to utf-8 if it can't tell.
        response.encoding = response.apparent_encoding or "utf-8"
        # If the page is mostly empty, it's probably JavaScript-rendered.
        # In that case, return it anyway — the caller can decide to retry
        # with Playwright. For v1, requests covers most company sites.
        return response.text
    except Exception as e:
        print(f"  [fetch failed] {url} — {e}")
        return None


# ---------------------------------------------------------------------------
# Extract clean text + links from HTML
# ---------------------------------------------------------------------------
def extract_text(html: str) -> str:
    """Remove menus, ads, nav, footer, scripts — return clean readable text."""
    soup = BeautifulSoup(html, "html.parser")

    # Remove junk tags
    for tag in soup(["script", "style", "nav", "header", "footer",
                     "aside", "form", "noscript", "iframe"]):
        tag.decompose()

    # Remove common cookie / popup / ad containers by class name
    for tag in soup.find_all(class_=lambda c: c and any(
            word in c.lower() for word in ["cookie", "popup", "modal", "advert"])):
        tag.decompose()

    text = soup.get_text(separator="\n")

    # Clean up: drop empty lines, strip whitespace, join
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


def extract_links(html: str, base_url: str) -> list[str]:
    """
    Return all internal links on a page, deduped.
    Skips PDFs, images, mailto:, tel:, and external / social links.
    """
    soup = BeautifulSoup(html, "html.parser")
    base_netloc = urlparse(base_url).netloc
    links: set[str] = set()

    skip_ext = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg",
                ".zip", ".mp4", ".mp3", ".css", ".js")

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base_url, href)
        parsed = urlparse(full)
        # Internal links only, same domain, no file downloads
        if parsed.netloc != base_netloc:
            continue
        if parsed.path.lower().endswith(skip_ext):
            continue
        # Drop the fragment (#section) — same page, and normalize
        # so /about and /about/ count as the same URL (Fix 1)
        clean = normalize_url(parsed._replace(fragment="").geturl())
        # Skip legal / privacy pages — Fix 2 (refined, see SKIP_PATH_WORDS)
        if is_skippable_url(clean):
            continue
        links.add(clean)

    return sorted(links)


# ---------------------------------------------------------------------------
# Crawl a whole site
# ---------------------------------------------------------------------------
def crawl_website(url: str, max_pages: int = 20, delay: float = 0.5) -> list[dict]:
    """
    Crawl a site, starting at `url`, up to `max_pages` pages.
    Breadth-first: homepage first, then its links, then their links.

    Returns a list of dicts:
        [{"url": ..., "title": ..., "text": ...}, ...]

    Polite by design: respects robots.txt, 0.5s delay between requests,
    same-domain links only.
    """
    # Normalise the start URL (Fix 1)
    if not url.startswith("http"):
        url = "https://" + url
    url = normalize_url(url)

    to_visit: list[str] = [url]
    visited: set[str] = set()
    seen_text_hashes: set[str] = set()
    pages: list[dict] = []

    while to_visit and len(pages) < max_pages:
        current = to_visit.pop(0)
        if current in visited:
            continue
        visited.add(current)

        if not is_allowed_by_robots(current):
            print(f"  [robots.txt blocks] {current}")
            continue

        print(f"  Crawling ({len(pages) + 1}/{max_pages}): {current}")
        html = fetch_page(current)
        if not html:
            continue

        soup = BeautifulSoup(html, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else ""
        text = extract_text(html)

        # Block-page detection (Amazon test, Dec 6): don't count a
        # "Access restricted" page as real content.
        if is_block_page(text):
            print(f"  [block page, skipping] {current}")
            continue

        # Content dedupe (Coca-Cola test): different URLs, identical text.
        import hashlib
        text_hash = hashlib.md5(text.encode("utf-8", errors="ignore")).hexdigest()
        if text_hash in seen_text_hashes:
            print(f"  [duplicate content, skipping] {current}")
            continue
        seen_text_hashes.add(text_hash)

        pages.append({
            "url": current,
            "title": title,
            "text": text,
        })

        # Queue new internal links, in order
        for link in extract_links(html, current):
            if link not in visited and link not in to_visit:
                to_visit.append(link)

        time.sleep(delay)  # be polite — don't hammer the site

    return pages


# ---------------------------------------------------------------------------
# Main wrapper — what the LLM actually gets
# ---------------------------------------------------------------------------
def get_website_content(url: str, max_pages: int = 20) -> str:
    """
    Crawl a site and return ONE combined text blob for the LLM,
    with each page labelled by its title + URL.
    """
    pages = crawl_website(url, max_pages=max_pages)

    parts = []
    for page in pages:
        parts.append(f"--- Page: {page['title']} ({page['url']}) ---\n{page['text']}")

    combined = "\n\n".join(parts)
    print(f"\nCrawled {len(pages)} pages, {len(combined):,} characters total.")
    return combined


# ---------------------------------------------------------------------------
# Test it
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Try it on a small site first — this one is crawler-friendly
    content = get_website_content("https://example.com", max_pages=5)
    print("\n--- First 500 characters ---")
    print(content[:500])
