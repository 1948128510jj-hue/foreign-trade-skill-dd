"""bg_core — Foreign Trade Prospect Background Check Engine

foreign-trade-skill-dd: A multi-source prospect research tool for foreign trade.
Performs automated background checks on potential B2B customers using web search,
social media analysis, and intelligent scoring.
"""

from .searcher import ProspectSearcher
from .scraper import scrape_website, scrape_linkedin_company, check_instagram
from .scorer import ProspectScorer
from .reporter import generate_report
from .templates import get_template, get_all_templates_for_profile

__version__ = "0.1.0"
__all__ = [
    "ProspectSearcher",
    "scrape_website",
    "scrape_linkedin_company",
    "check_instagram",
    "ProspectScorer",
    "generate_report",
    "get_template",
    "get_all_templates_for_profile",
]
