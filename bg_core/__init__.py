"""bg_core v0.2 — Foreign Trade Prospect Background Check Engine

New in v0.2:
- Red flag detection (10 standard warning signs)
- Buying signal detection (funding, hiring, competitor usage)
- Domain WHOIS & email verification
- Wayback Machine history check
- Country business registry lookup
- Risk tier-based payment recommendations
- ICP (Ideal Customer Profile) scoring
"""

from .searcher import ProspectSearcher
from .scraper import scrape_website, scrape_linkedin_company, check_instagram
from .scorer import ProspectScorer
from .reporter import generate_report
from .templates import get_template, get_all_templates_for_profile
from .redflags import RedFlagChecker
from .signals import SignalDetector
from .verifier import ProspectVerifier, check_email_domain, check_domain_age, get_registry

__version__ = "0.2.0"
__all__ = [
    "ProspectSearcher",
    "scrape_website", "scrape_linkedin_company", "check_instagram",
    "ProspectScorer",
    "generate_report",
    "get_template", "get_all_templates_for_profile",
    "RedFlagChecker",
    "SignalDetector",
    "ProspectVerifier",
    "check_email_domain", "check_domain_age", "get_registry",
]
