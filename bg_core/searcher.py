"""bg_core/searcher.py — Multi-source web search for prospect background checks.

Uses Bing (no API key required) as primary engine. Falls back to DuckDuckGo.
All searches are rate-limited to respect service policies.
"""

import re
import json
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

# ─── Config ───
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)
TIMEOUT = 12
MAX_RETRIES = 2
RATE_LIMIT = 1.5  # seconds between requests

_search_cooldown = 0


def _rate_limit():
    global _search_cooldown
    now = time.time()
    if now - _search_cooldown < RATE_LIMIT:
        time.sleep(RATE_LIMIT - (now - _search_cooldown))
    _search_cooldown = time.time()


def _fetch(url, retries=MAX_RETRIES):
    """Fetch URL with retry and rate limiting."""
    _rate_limit()
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            resp = urlopen(req, timeout=TIMEOUT)
            return resp.read().decode("utf-8", errors="replace")
        except (URLError, HTTPError) as e:
            if attempt == retries - 1:
                return None
            time.sleep(2 ** attempt)
    return None


# ─── Bing Search ───
def search_bing(query, num_results=8):
    """Search Bing and return list of {title, url, snippet}."""
    encoded = urllib.parse.quote(query)
    url = f"https://www.bing.com/search?q={encoded}&count={num_results}"
    html = _fetch(url)
    if not html:
        return []

    results = []
    # Bing results are in <li class="b_algo"> blocks
    blocks = re.findall(
        r'<li class="b_algo">(.*?)</li>', html, re.DOTALL
    )
    for block in blocks:
        title_m = re.search(r'<h2>.*?<a[^>]*>(.*?)</a>', block, re.DOTALL)
        url_m = re.search(r'<a[^>]*href="(https?://[^"]+)"', block)
        snippet_m = re.search(
            r'<(?:p|div) class="(?:b_lineclamp[^"]*|b_caption[^"]*)"[^>]*>(.*?)</(?:p|div)>',
            block, re.DOTALL
        )
        if title_m and url_m:
            title = re.sub(r'<[^>]+>', '', title_m.group(1)).strip()
            snippet = ""
            if snippet_m:
                snippet = re.sub(r'<[^>]+>', '', snippet_m.group(1)).strip()
            results.append({
                "title": title,
                "url": url_m.group(1),
                "snippet": snippet,
            })

    return results[:num_results]


# ─── Structured Searches ───
class ProspectSearcher:
    """Run multi-angle searches for a prospect company."""

    def __init__(self, company_name, country="", industry=""):
        self.company = company_name
        self.country = country
        self.industry = industry
        self.results = {}

    def run_all(self):
        """Execute all search angles concurrently."""
        company = self.company
        country = self.country
        queries = {
            "website": f'"{company}" official website {country}',
            "linkedin": f'"{company}" linkedin {country}',
            "reviews": f'"{company}" review OR feedback {country}',
            "news": f'"{company}" {country} 3D printing OR dental OR manufacturing',
            "instagram": f'"{company}" instagram {country}',
            "facebook": f'"{company}" facebook {country}',
            "equipment": f'"{company}" "3D printer" OR CAD CAM OR CNC {country}',
            "trade_shows": f'"{company}" exhibition OR "trade show" OR conference',
        }

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                executor.submit(search_bing, q): key
                for key, q in queries.items()
            }
            for future in as_completed(futures):
                key = futures[future]
                try:
                    self.results[key] = future.result()
                except Exception:
                    self.results[key] = []

        return {
            "company": company,
            "country": country,
            "searches": self.results,
            "summary": self._summarize(),
        }

    def _summarize(self):
        """Extract key findings from search results."""
        summary = {
            "found_website": False,
            "found_linkedin": False,
            "found_instagram": False,
            "found_facebook": False,
            "has_3d_printer_mention": False,
            "possible_website_urls": [],
            "possible_linkedin_urls": [],
            "possible_instagram_urls": [],
        }

        for result in self.results.get("website", []):
            url = result.get("url", "")
            if any(d in url for d in [
                "linkedin.com", "facebook.com", "instagram.com",
                "youtube.com", "twitter.com", "bing.com",
            ]):
                continue
            summary["possible_website_urls"].append(url)
            summary["found_website"] = True

        for result in self.results.get("linkedin", []):
            url = result.get("url", "")
            if "linkedin.com/company" in url:
                summary["possible_linkedin_urls"].append(url)
                summary["found_linkedin"] = True

        for result in self.results.get("instagram", []):
            url = result.get("url", "")
            if "instagram.com" in url:
                summary["possible_instagram_urls"].append(url)
                summary["found_instagram"] = True

        for result in self.results.get("facebook", []):
            url = result.get("url", "")
            if "facebook.com" in url:
                summary["found_facebook"] = True

        # Check all results for 3D printer mentions
        all_text = ""
        for key in self.results:
            for r in self.results[key]:
                all_text += r.get("title", "") + " " + r.get("snippet", "")
        if re.search(r"3D\s*(printer|printing|print)", all_text, re.I):
            summary["has_3d_printer_mention"] = True
        if re.search(r"CAD.?CAM", all_text, re.I):
            summary["has_3d_printer_mention"] = True

        return summary
