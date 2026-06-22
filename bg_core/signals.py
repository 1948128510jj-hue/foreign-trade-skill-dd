"""bg_core/signals.py — Buying signal & trigger event detection.

Detects high-intent signals from search/scrape results:
- Funding announcements
- Key hires (new VP/Director in last 90 days)
- Job postings (hiring for roles your product addresses)
- Competitor usage
- Trade show participation
- Growth signals (headcount expansion)

Based on the Signal-Based Selling framework.
"""

import re
from datetime import datetime, timedelta


# ─── Signal Patterns ───
FUNDING_PATTERNS = [
    (r'(?:raised|secured|closed|announced)\s+(?:a\s+)?\$?(\d+(?:\.\d+)?)\s*([MB])\s*(?:in\s+)?(?:series\s+[A-E]|seed|pre-seed|funding|investment|round)', 3),
    (r'(?:series\s+[A-E]|seed|pre-seed)\s+(?:round|funding|investment|financing)', 2),
    (r'(?:venture|VC|angel|investor)\s+(?:backed|funded|invested)', 2),
    (r'valuation\s+(?:of\s+)?\$?\d+', 1),
]

HIRING_PATTERNS = [
    (r'(?:hired|appointed|joined|named)\s+(?:new\s+)?(?:VP|Vice\s*President|Director|Head|Chief|Manager|Lead)', 3),
    (r'(?:announces?|welcomes?)\s+(?:new\s+)?(?:VP|Vice\s*President|Director|Head)', 3),
    (r'(?:promoted\s+to|elevated\s+to)\s+(?:VP|Director|Manager)', 2),
]

JOB_POSTING_PATTERNS = [
    (r'(?:hiring|looking\s+for|seeking|recruiting)\s+(?:a\s+)?(?:3D\s*(?:printer|printing)|CAD|engineer|technician|designer|operator)', 2),
    (r'(?:careers?|jobs?|positions?|openings?|join\s+(?:our|the)\s+team)', 1),
    (r'we\'?re\s+hiring', 1),
]

COMPETITOR_PATTERNS = [
    (r'(?:using|powered\s+by|built\s+with)\s+(?:Phrozen|Elegoo|Anycubic|Formlabs|Siraya|Esun|Sunlu)', 2),
    (r'(?:switching|migrating)\s+(?:from|away\s+from)', 1),
]

TRADE_SHOW_PATTERNS = [
    (r'(?:exhibiting|exhibited|attended|at)\s+(?:CES|Formnext|TCT|RAPID|Canton\s+Fair|Interzum|IDS|Lab\s+Day|LMT)', 2),
    (r'(?:trade\s+show|exhibition|expo|conference|fair)\s+(?:in|at)', 1),
    (r'booth\s+(?:#|number|at)', 1),
]

GROWTH_PATTERNS = [
    (r'(?:grew|grown|growing|expanded|scaling)\s+(?:by\s+)?(\d+)', 1),
    (r'(?:doubled|tripled|quadrupled)\s+(?:in|over|since)', 2),
    (r'(?:new\s+(?:office|location|facility|warehouse|branch))', 2),
    (r'headcount\s+(?:grew|increased|expanded)', 2),
]


# ─── Signal Detector ───
class SignalDetector:
    """Detect buying signals and trigger events from text corpus."""

    def __init__(self, search_data, scrape_data):
        """
        Args:
            search_data: dict from ProspectSearcher.run_all()
            scrape_data: dict from website/LinkedIn/Instagram scrapers
        """
        self.search = search_data
        self.scrape = scrape_data

        # Build text corpus from all sources
        self.corpus = self._build_corpus()

    def _build_corpus(self):
        """Combine all text sources into one corpus."""
        texts = []

        # Search results
        searches = self.search.get("searches", {})
        for key, results in searches.items():
            for r in results:
                texts.append(r.get("title", ""))
                texts.append(r.get("snippet", ""))

        # Scraped website
        website = self.scrape.get("website", {})
        if not website.get("error"):
            texts.append(website.get("about_text", ""))
            texts.append(website.get("title", ""))

        # LinkedIn
        linkedin = self.scrape.get("linkedin", {})
        if not linkedin.get("error"):
            texts.append(linkedin.get("description", ""))

        # Instagram
        ig = self.scrape.get("instagram", {})
        if ig.get("found"):
            texts.append(ig.get("bio", ""))

        return " ".join(texts)

    def detect_all(self):
        """Run all signal detectors.

        Returns dict with:
        - funding_signals: list of matches
        - hiring_signals: list of matches
        - job_signals: list of matches
        - competitor_signals: list of matches
        - trade_show_signals: list of matches
        - growth_signals: list of matches
        - total_signal_score: int
        - strongest_signal: str (best hook for outreach)
        """
        results = {}

        for name, patterns in [
            ("funding", FUNDING_PATTERNS),
            ("hiring", HIRING_PATTERNS),
            ("job_postings", JOB_POSTING_PATTERNS),
            ("competitor_usage", COMPETITOR_PATTERNS),
            ("trade_shows", TRADE_SHOW_PATTERNS),
            ("growth", GROWTH_PATTERNS),
        ]:
            matches = []
            for pattern, weight in patterns:
                found = re.findall(pattern, self.corpus, re.IGNORECASE)
                for f in found:
                    match_text = f if isinstance(f, str) else " ".join(str(x) for x in f if x)
                    if match_text.strip():
                        matches.append({"text": match_text.strip(), "weight": weight})

            # Deduplicate
            seen = set()
            unique = []
            for m in matches:
                if m["text"].lower() not in seen:
                    seen.add(m["text"].lower())
                    unique.append(m)

            results[f"{name}_signals"] = unique[:5]  # Top 5

        # Calculate scores
        signal_weights = {
            "funding_signals": 15,
            "hiring_signals": 15,
            "job_postings_signals": 12,
            "competitor_usage_signals": 8,
            "trade_shows_signals": 5,
            "growth_signals": 5,
        }

        total = 0
        for key, cap in signal_weights.items():
            signals = results.get(key.replace("_signals", "_signals"), results.get(key, []))
            # Handle both naming conventions
            if not signals:
                signals = results.get(key, [])
            score = min(cap, sum(s.get("weight", 0) for s in signals))
            total += score

        results["total_signal_score"] = min(40, total)  # Cap at 40

        # Best hook
        priority = ["funding_signals", "hiring_signals", "job_postings_signals",
                    "competitor_usage_signals", "trade_shows_signals", "growth_signals"]
        best = None
        for key in priority:
            if results.get(key):
                best = results[key][0]
                break
        results["strongest_signal"] = best

        return results
