"""bg_core/searcher.py v0.3 — Multi-engine web search for prospect background checks.

Engines: Bing (global), Baidu (China), 360 Search (China fallback)
Auto-selects engine based on country (CN -> Baidu, others -> Bing).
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


# ─── Baidu Search ───
def search_baidu(query, num_results=8):
    """Search Baidu (China) and return list of {title, url, snippet}."""
    encoded = urllib.parse.quote(query)
    url = f"https://www.baidu.com/s?wd={encoded}&rn={num_results}"
    html = _fetch(url)
    if not html:
        return []

    results = []
    # Baidu results: <div class="result c-container"> or <h3 class="t"> with <a>
    blocks = re.findall(
        r'<div[^>]*class="[^"]*result[^"]*c-container[^"]*"[^>]*>(.*?)</div>\s*</div>',
        html, re.DOTALL
    )
    if not blocks:
        # Fallback: simpler pattern
        blocks = re.findall(
            r'<h3[^>]*class="[^"]*t[^"]*"[^>]*>(.*?)</h3>',
            html, re.DOTALL
        )
        for block in blocks:
            title_m = re.search(r'<a[^>]*>(.*?)</a>', block, re.DOTALL)
            url_m = re.search(r'href="(https?://[^"]+)"', block)
            if title_m and url_m and "baidu.com" not in url_m.group(1):
                results.append({
                    "title": re.sub(r'<[^>]+>', '', title_m.group(1)).strip(),
                    "url": url_m.group(1),
                    "snippet": "",
                })
    else:
        for block in blocks:
            title_m = re.search(r'<h3[^>]*>.*?<a[^>]*>(.*?)</a>', block, re.DOTALL)
            if not title_m:
                title_m = re.search(r'<a[^>]*>(.*?)</a>', block, re.DOTALL)
            url_m = re.search(r'href="(https?://[^"]+)"', block)
            snippet_m = re.search(
                r'<span[^>]*class="[^"]*content-right_[^"]*"[^>]*>(.*?)</span>',
                block, re.DOTALL
            )
            if not snippet_m:
                snippet_m = re.search(
                    r'<div[^>]*class="[^"]*c-abstract[^"]*"[^>]*>(.*?)</div>',
                    block, re.DOTALL
                )
            if title_m and url_m:
                results.append({
                    "title": re.sub(r'<[^>]+>', '', title_m.group(1)).strip(),
                    "url": url_m.group(1),
                    "snippet": re.sub(r'<[^>]+>', '', snippet_m.group(1)).strip() if snippet_m else "",
                })

    return results[:num_results]


def search_360(query, num_results=8):
    """Search 360 Search (China fallback) and return list of {title, url, snippet}."""
    encoded = urllib.parse.quote(query)
    url = f"https://www.so.com/s?q={encoded}&pn=1&src=srp"
    html = _fetch(url)
    if not html:
        return []

    results = []
    blocks = re.findall(
        r'<li[^>]*class="[^"]*res-list[^"]*"[^>]*>(.*?)</li>',
        html, re.DOTALL
    )
    for block in blocks:
        title_m = re.search(r'<a[^>]*>(.*?)</a>', block, re.DOTALL)
        url_m = re.search(r'href="(https?://[^"]+)"', block)
        snippet_m = re.search(
            r'<p[^>]*class="[^"]*res-desc[^"]*"[^>]*>(.*?)</p>',
            block, re.DOTALL
        )
        if title_m and url_m:
            results.append({
                "title": re.sub(r'<[^>]+>', '', title_m.group(1)).strip(),
                "url": url_m.group(1),
                "snippet": re.sub(r'<[^>]+>', '', snippet_m.group(1)).strip() if snippet_m else "",
            })

    return results[:num_results]


# ─── Engine Selection ───
def select_search_engine(country=""):
    """Select search engine based on country."""
    cn_countries = ["China", "CN", "cn", "china"]
    if any(c in country for c in cn_countries):
        return "baidu"
    return "bing"


def search_with_engine(query, engine="bing", num_results=8):
    """Search with specified engine."""
    engines = {
        "bing": search_bing,
        "baidu": search_baidu,
        "360": search_360,
    }
    func = engines.get(engine, search_bing)
    return func(query, num_results)


# ─── Structured Searches ───
class ProspectSearcher:
    """Run multi-angle searches for a prospect company."""

    def __init__(self, company_name, country="", industry=""):
        self.company = company_name
        self.country = country
        self.industry = industry
        self.results = {}
        self.engine = select_search_engine(country)

    def run_all(self):
        """Execute all search angles concurrently with engine selection."""
        company = self.company
        country = self.country
        engine = self.engine

        # Base queries (all countries)
        queries = {
            "website": f'"{company}" official website {country}',
            "linkedin": f'"{company}" linkedin {country}',
            "reviews": f'"{company}" review OR feedback {country}',
            "news": f'"{company}" {country} 3D printing OR dental OR manufacturing',
            "instagram": f'"{company}" instagram {country}',
            "facebook": f'"{company}" facebook {country}',
        }

        # China-specific additional queries
        if engine == "baidu":
            queries.update({
                "icp_beian": f'"{company}" ICP OR 备案 OR 工商注册',
                "zhihu": f'"{company}" 知乎 OR 评价 OR 怎么样',
                "industry_news": f'"{company}" 3D打印 树脂 材料',
                "b2b_platform": f'"{company}" 阿里巴巴 OR 1688 OR 阿里国际站',
            })
        else:
            queries.update({
                "equipment": f'"{company}" "3D printer" OR CAD CAM OR CNC {country}',
                "trade_shows": f'"{company}" exhibition OR "trade show" OR conference',
            })

        # Also search in Chinese if company contains CJK characters
        has_cjk = any('一' <= c <= '鿿' for c in company)
        if has_cjk and engine != "baidu":
            # Dual-engine: also try Baidu for Chinese company names
            queries_cn = {
                f"{key}_cn": q.replace(country, country + " 中国")
                for key, q in queries.items()
                if key in ("website", "news", "reviews")
            }
        else:
            queries_cn = {}

        all_queries = {**queries, **queries_cn}

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {}
            for key, q in all_queries.items():
                # Use Baidu for _cn suffixed queries
                use_engine = "baidu" if key.endswith("_cn") else engine
                search_func = lambda q=q, eng=use_engine: search_with_engine(q, eng)
                futures[executor.submit(search_func)] = key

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
