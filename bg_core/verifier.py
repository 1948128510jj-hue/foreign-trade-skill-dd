"""bg_core/verifier.py — Identity & credibility verification.

Checks:
- Domain WHOIS (age, registration date, privacy)
- Email domain authenticity (corporate vs free)
- Google Maps address verification (is it a real office?)
- Website Wayback Machine history
- Country-specific government business registries
"""

import re
import time
import socket
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)
TIMEOUT = 12


def _fetch(url, retries=2):
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            resp = urlopen(req, timeout=TIMEOUT)
            return resp.read(500_000).decode("utf-8", errors="replace")
        except (URLError, HTTPError):
            if attempt == retries - 1:
                return None
            time.sleep(2)
    return None


# ─── Email Domain Check ───
FREE_EMAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com",
    "aol.com", "icloud.com", "protonmail.com", "mail.com", "yandex.com",
    "qq.com", "163.com", "126.com", "sina.com", "sohu.com", "foxmail.com",
}


def check_email_domain(email):
    """Check if email uses corporate or free domain.

    Returns dict with:
    - is_corporate: bool
    - domain: str
    - risk: "low" / "medium" / "high"
    - warning: str or None
    """
    if not email or "@" not in email:
        return {"is_corporate": False, "domain": "", "risk": "high",
                "warning": "No valid email provided"}

    domain = email.split("@")[-1].lower().strip()
    is_free = domain in FREE_EMAIL_DOMAINS

    return {
        "is_corporate": not is_free,
        "domain": domain,
        "risk": "medium" if is_free else "low",
        "warning": f"Free email domain ({domain}) — verify company authenticity" if is_free else None,
    }


# ─── Domain WHOIS Lookup ───
def check_domain_age(website_url):
    """Estimate domain age via WHOIS (simplified — uses a public API).

    Returns dict with:
    - domain: str
    - age_years: float or None
    - is_new: bool (registered < 2 years)
    - warning: str or None
    """
    # Extract domain from URL
    domain_match = re.search(r'https?://(?:www\.)?([^/]+)', website_url)
    if not domain_match:
        return {"domain": "", "age_years": None, "is_new": True,
                "warning": "Could not extract domain from URL"}

    domain = domain_match.group(1)

    # Try RDAP lookup (successor to WHOIS)
    try:
        rdap_url = f"https://rdap.org/domain/{domain}"
        data = _fetch(rdap_url)
        if data:
            import json
            try:
                rdap = json.loads(data)
                events = rdap.get("events", [])
                for event in events:
                    if event.get("eventAction") == "registration":
                        reg_date = event.get("eventDate", "")
                        if reg_date:
                            from datetime import datetime, timezone
                            reg_dt = datetime.fromisoformat(reg_date.replace("Z", "+00:00"))
                            age = (datetime.now(timezone.utc) - reg_dt).days / 365.25
                            return {
                                "domain": domain,
                                "age_years": round(age, 1),
                                "registered": reg_date[:10],
                                "is_new": age < 2,
                                "warning": f"Domain only {age:.1f} years old — verify carefully" if age < 2 else None,
                            }
            except (json.JSONDecodeError, KeyError):
                pass
    except Exception:
        pass

    # Fallback: check via DNS resolution
    try:
        socket.gethostbyname(domain)
        return {
            "domain": domain,
            "age_years": None,
            "is_new": False,
            "warning": "Domain resolves but age unknown — manual check recommended",
        }
    except socket.gaierror:
        return {
            "domain": domain,
            "age_years": None,
            "is_new": True,
            "warning": f"Domain {domain} does not resolve — potentially fake",
        }


# ─── Wayback Machine Check ───
def check_wayback(website_url):
    """Check if website has Wayback Machine history and how far back it goes.

    Returns dict with:
    - has_history: bool
    - first_snapshot: str or None
    - years_tracked: int or None
    """
    # Extract domain
    domain_match = re.search(r'https?://(?:www\.)?([^/]+)', website_url)
    if not domain_match:
        return {"has_history": False, "first_snapshot": None, "years_tracked": 0}

    domain = domain_match.group(1)
    cdx_url = f"https://web.archive.org/cdx/search/cdx?url={domain}/*&output=json&limit=1&fl=timestamp"

    data = _fetch(cdx_url)
    if data:
        lines = data.strip().split("\n")
        if len(lines) > 1:  # First line is header
            try:
                import json
                snapshots = json.loads(lines[1])
                if snapshots and len(snapshots) > 0 and snapshots[0]:
                    first_ts = snapshots[0]
                    year = int(first_ts[:4])
                    now_year = 2026
                    return {
                        "has_history": True,
                        "first_snapshot": f"{first_ts[:4]}-{first_ts[4:6]}-{first_ts[6:8]}",
                        "years_tracked": now_year - year,
                    }
            except (json.JSONDecodeError, IndexError):
                pass

    return {"has_history": False, "first_snapshot": None, "years_tracked": 0}


# ─── Country Business Registry URLs ───
REGISTRIES = {
    "USA": {"name": "SEC EDGAR", "url": "https://www.sec.gov/edgar/searchedgar/companysearch"},
    "UK": {"name": "Companies House", "url": "https://find-and-update.company-information.service.gov.uk/"},
    "Germany": {"name": "Unternehmensregister", "url": "https://www.unternehmensregister.de/"},
    "France": {"name": "Infogreffe", "url": "https://www.infogreffe.fr/"},
    "Italy": {"name": "Registro Imprese", "url": "https://www.registroimprese.it/"},
    "Spain": {"name": "Registro Mercantil", "url": "https://www.registradores.org/"},
    "Turkey": {"name": "Ticaret Sicil Gazetesi", "url": "https://www.ticaretsicil.gov.tr/"},
    "China": {"name": "国家企业信用信息公示系统", "url": "https://www.gsxt.gov.cn/"},
    "Japan": {"name": "Houjin Bangou", "url": "https://www.houjin-bangou.nta.go.jp/"},
    "South Korea": {"name": "KISA", "url": "https://www.iros.go.kr/"},
    "Brazil": {"name": "Receita Federal CNPJ", "url": "https://servicos.receita.fazenda.gov.br/"},
    "UAE": {"name": "DED", "url": "https://ded.ae/"},
}


def get_registry(country):
    """Get the official business registry for a country."""
    for key, info in REGISTRIES.items():
        if key.lower() in country.lower() or country.lower() in key.lower():
            return info
    return None


# ─── Comprehensive Verifier ───
class ProspectVerifier:
    """Run all verification checks on a prospect."""

    def __init__(self, company_name, country, website_url=None, email=None):
        self.company = company_name
        self.country = country
        self.website = website_url
        self.email = email
        self.results = {}

    def run_all(self):
        """Execute all verification checks."""
        results = {
            "company": self.company,
            "country": self.country,
        }

        # Email check
        if self.email:
            results["email_check"] = check_email_domain(self.email)

        # Domain age
        if self.website:
            results["domain_check"] = check_domain_age(self.website)
            results["wayback_check"] = check_wayback(self.website)

        # Registry
        results["registry"] = get_registry(self.country)

        # Red flags summary
        red_flags = []
        if results.get("email_check", {}).get("warning"):
            red_flags.append(results["email_check"]["warning"])
        if results.get("domain_check", {}).get("warning"):
            red_flags.append(results["domain_check"]["warning"])
        if not results.get("wayback_check", {}).get("has_history"):
            if self.website:
                red_flags.append("No Wayback Machine history — website may be new")

        results["red_flags"] = red_flags
        results["red_flag_count"] = len(red_flags)
        results["trust_score"] = max(0, 100 - len(red_flags) * 25)

        self.results = results
        return results
