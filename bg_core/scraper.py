"""bg_core/scraper.py — Website and social media content extraction.

Extracts structured data from:
- Company websites (About, Equipment, Services pages)
- LinkedIn company pages (public)
- Instagram profiles (public)

All scraping uses public pages only — no login required.
"""

import re
import time
import urllib.parse
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)
TIMEOUT = 15


def _fetch(url, retries=2):
    """Fetch URL with retry."""
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            resp = urlopen(req, timeout=TIMEOUT)
            # Read up to 500KB max
            return resp.read(500_000).decode("utf-8", errors="replace")
        except (URLError, HTTPError) as e:
            if attempt == retries - 1:
                return None
            time.sleep(2)
    return None


def _clean_html(html):
    """Strip HTML tags and normalize whitespace."""
    if not html:
        return ""
    # Remove scripts and styles
    html = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.I)
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', html)
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    # Decode entities
    text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' ')
    return text.strip()


# ─── Website Scraper ───
def scrape_website(url):
    """Scrape a company website and extract structured info.

    Returns dict with:
    - title: page title
    - about_text: extracted about/company info
    - equipment_mentions: list of equipment found
    - services: list of services mentioned
    - key_phrases: notable phrases
    """
    html = _fetch(url)
    if not html:
        return {"error": f"Could not fetch {url}"}

    text = _clean_html(html)
    title_m = re.search(r'<title[^>]*>(.*?)</title>', html, re.I | re.DOTALL)
    title = _clean_html(title_m.group(1)) if title_m else ""

    result = {
        "url": url,
        "title": title[:200],
        "about_text": "",
        "equipment_mentions": [],
        "services": [],
        "key_phrases": [],
    }

    # Extract equipment mentions
    equipment_patterns = [
        (r'(?:3D\s*[Pp]rinter[s]?|3[Dd]\s*[Pp]rinting)', "3D Printing"),
        (r'CAD\s*/\s*CAM', "CAD/CAM"),
        (r'(?:CNC|milling\s*machine|freze)', "CNC/Milling"),
        (r'(?:DLP|LCD|SLA|MSLA)', "Resin 3D Printer"),
        (r'(?:laser|zirconi[au]m|zirkonyum)', "Laser/Zirconium"),
        (r'(?:scanner|intraoral|intra-oral)', "Dental Scanner"),
    ]
    for pattern, label in equipment_patterns:
        if re.search(pattern, text, re.I):
            result["equipment_mentions"].append(label)

    # Extract services
    service_patterns = [
        (r'(?:dental\s*prosthes|protez|prosthodont)', "Dental Prosthetics"),
        (r'(?:orthodont|ortodont)', "Orthodontics"),
        (r'(?:implant|implantolo)', "Implants"),
        (r'(?:restor|restorasyon)', "Restoration"),
        (r'(?:crown|bridge|kuron|kopru)', "Crown & Bridge"),
        (r'(?:aesthetic|esthetic) dentistry', "Aesthetic Dentistry"),
    ]
    for pattern, label in service_patterns:
        if re.search(pattern, text, re.I):
            result["services"].append(label)

    # Extract about text (look for common About sections)
    about_indicators = [
        r'(?:about\s*us|hakkımızda|who\s*we\s*are|our\s*story|company\s*profile)',
    ]
    for indicator in about_indicators:
        match = re.search(
            indicator + r'.{0,500}', text, re.I
        )
        if match:
            excerpt = match.group(0)[:500]
            result["about_text"] = excerpt
            break

    if not result["about_text"]:
        # Take first 400 chars after title as fallback
        result["about_text"] = text[title_m.end():title_m.end()+400] if title_m else text[:400]

    # Key phrases
    key_words = [
        "quality", "innovation", "technology", "precision", "digital",
        "modern", "professional", "experienced", "certified", "ISO",
        "laboratory", "lab", "clinic", "dental", "manufacturing",
        "production", "service", "solution",
    ]
    for word in key_words:
        count = len(re.findall(r'\b' + word + r'\b', text, re.I))
        if count >= 3:
            result["key_phrases"].append(word)

    return result


# ─── LinkedIn Public Scraper ───
def scrape_linkedin_company(url):
    """Attempt to fetch public LinkedIn company page info."""
    html = _fetch(url)
    if not html:
        return {"error": f"Could not fetch {url}"}

    text = _clean_html(html)
    result = {
        "url": url,
        "company_name": "",
        "industry": "",
        "size": "",
        "headquarters": "",
        "description": "",
    }

    # Extract from meta tags and page text
    title_m = re.search(r'<title[^>]*>(.*?)</title>', html, re.I)
    if title_m:
        title = _clean_html(title_m.group(1))
        # LinkedIn titles are like "Company Name | LinkedIn"
        result["company_name"] = title.split("|")[0].strip()

    # Look for employee count
    size_match = re.search(
        r'(\d+[-–]\d+|\d+\+?)\s*(employees|employees|calışan)', text, re.I
    )
    if size_match:
        result["size"] = size_match.group(0)

    # Look for industry
    industry_match = re.search(
        r'(Dental|Medical\s*Device|Manufacturing|Printing|3D\s*Printing|'
        r'Health(?:care)?|Technology|Design)[^<]{0,50}',
        text, re.I
    )
    if industry_match:
        result["industry"] = industry_match.group(0).strip()

    # Description — first paragraph after the company name
    desc_match = re.search(
        r'<p[^>]*class="[^"]*description[^"]*"[^>]*>(.*?)</p>',
        html, re.I | re.DOTALL
    )
    if desc_match:
        result["description"] = _clean_html(desc_match.group(1))[:500]

    return result


# ─── Instagram Public Info ───
def check_instagram(username_or_url):
    """Check if Instagram profile exists and get basic info."""
    # Extract username from URL if needed
    username = username_or_url
    if "/" in username_or_url:
        m = re.search(r'instagram\.com/([^/?]+)', username_or_url)
        if m:
            username = m.group(1)

    url = f"https://www.instagram.com/{username}/"
    html = _fetch(url)
    if not html:
        return {"found": False, "username": username}

    text = _clean_html(html)
    result = {
        "found": True,
        "username": username,
        "url": url,
        "bio": "",
        "post_count": 0,
        "follower_count": 0,
        "is_business": "business" in html.lower() or "professional" in html.lower(),
    }

    # Try to extract follower count from meta/JSON
    count_match = re.search(
        r'(\d+(?:,\d+)*)\s*(?:followers|takipçi)', text, re.I
    )
    if count_match:
        result["follower_count"] = int(count_match.group(1).replace(",", ""))

    post_match = re.search(
        r'(\d+(?:,\d+)*)\s*(?:posts|gonderi)', text, re.I
    )
    if post_match:
        result["post_count"] = int(post_match.group(1).replace(",", ""))

    # Bio
    bio_match = re.search(
        r'"biography":"([^"]+)"', html
    )
    if bio_match:
        result["bio"] = bio_match.group(1)[:300]

    return result
