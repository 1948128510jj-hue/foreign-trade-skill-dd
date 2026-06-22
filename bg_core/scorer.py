"""bg_core/scorer.py — Prospect scoring and grading engine.

Scores prospects on a 100-point scale across 5 dimensions.
Outputs A/B/C grade with actionable recommendation.
"""


class ProspectScorer:
    """Score a prospect based on research findings."""

    # Dimension weights
    DIMENSIONS = {
        "decision_maker": {"weight": 25, "label": "Decision Maker / 决策权"},
        "has_equipment": {"weight": 30, "label": "Has 3D Printing Equipment / 有设备"},
        "online_presence": {"weight": 15, "label": "Online Presence / 线上存在"},
        "company_maturity": {"weight": 15, "label": "Company Maturity / 公司成熟度"},
        "activity_signal": {"weight": 15, "label": "Activity Signals / 活跃度"},
    }

    # Industry context multipliers
    INDUSTRY_BONUS = {
        "dental": 5,
        "bjd": 3,
        "designer_toys": 3,
        "manufacturing": 2,
        "general": 0,
        "unknown": 0,
    }

    def __init__(self, search_data, scrape_data, extra_info=None):
        """
        Args:
            search_data: dict from ProspectSearcher.run_all()
            scrape_data: dict from website/LinkedIn/Instagram scrapers
            extra_info: dict with manual observations (title, company size, etc.)
        """
        self.search = search_data
        self.scrape = scrape_data or {}
        self.extra = extra_info or {}
        self.scores = {}
        self.total = 0
        self.grade = "C"
        self.insights = []

    def evaluate(self):
        """Run all scoring dimensions and return result."""
        self._score_decision_maker()
        self._score_equipment()
        self._score_online_presence()
        self._score_company_maturity()
        self._score_activity()

        self.total = sum(self.scores.values())

        # Apply industry bonus
        industry = self.extra.get("industry", "unknown")
        bonus = self.INDUSTRY_BONUS.get(industry, 0)
        self.total += bonus
        if bonus:
            self.insights.append(f"Industry bonus: +{bonus} ({industry})")

        # Grade
        if self.total >= 70:
            self.grade = "A"
        elif self.total >= 50:
            self.grade = "B"
        else:
            self.grade = "C"

        # Generate recommendation
        recommendation = self._recommend()

        return {
            "total_score": self.total,
            "grade": self.grade,
            "dimension_scores": {
                dim: {
                    "score": self.scores.get(dim, 0),
                    "max": self.DIMENSIONS[dim]["weight"],
                    "label": self.DIMENSIONS[dim]["label"],
                }
                for dim in self.DIMENSIONS
            },
            "insights": self.insights,
            "recommendation": recommendation,
        }

    def _score_decision_maker(self):
        """Score based on whether contact is a decision maker."""
        score = 0
        title = self.extra.get("title", "").lower()
        job_title = self.extra.get("job_title", "").lower()

        combined = title + " " + job_title

        dm_titles = [
            "owner", "ceo", "founder", "director", "president",
            "partner", "manager", "head", "chief", "lead",
            "sahibi", "kurucu", "yonetici", "mudur",
        ]

        for t in dm_titles:
            if t in combined:
                score = 25
                self.insights.append(f"Decision maker: title contains '{t}'")
                break

        if score == 0:
            # Partial credit for senior roles
            senior_roles = ["specialist", "technician", "engineer", "designer", "artist"]
            for r in senior_roles:
                if r in combined:
                    score = 10
                    self.insights.append(f"Senior contributor: '{r}' — not final DM but influencer")
                    break

        if score == 0:
            score = 5  # Unknown, give minimal credit
            self.insights.append("Decision authority unknown — needs verification")

        self.scores["decision_maker"] = min(score, 25)

    def _score_equipment(self):
        """Score based on evidence of 3D printing equipment."""
        score = 0
        equipment = self.scrape.get("website", {}).get("equipment_mentions", [])

        # Also check search results
        summary = self.search.get("summary", {})
        if summary.get("has_3d_printer_mention"):
            score += 15
            self.insights.append("3D printing mentioned in search results")

        # Check scraped equipment
        high_value = ["3D Printing", "Resin 3D Printer", "DLP", "LCD", "SLA"]
        medium_value = ["CAD/CAM", "CNC/Milling", "Laser/Zirconium"]

        for eq in equipment:
            if any(h in eq for h in high_value):
                score += 15
                self.insights.append(f"High-value equipment found: {eq}")
                break
            elif any(m in eq for m in medium_value):
                score += 10
                self.insights.append(f"Medium-value equipment found: {eq}")

        # Check extra info
        if self.extra.get("has_3d_printer") is True:
            score = 30  # Confirmed
            self.insights.append("3D printer confirmed via manual check")

        self.scores["has_equipment"] = min(score, 30)

    def _score_online_presence(self):
        """Score based on having website, social media, etc."""
        score = 0
        summary = self.search.get("summary", {})

        if summary.get("found_website"):
            score += 8
            self.insights.append("Company website found")
        if summary.get("found_linkedin"):
            score += 4
            self.insights.append("LinkedIn company page found")
        if summary.get("found_instagram"):
            score += 2
            self.insights.append("Instagram profile found")
        if summary.get("found_facebook"):
            score += 1
            self.insights.append("Facebook page found")

        # Extra credit for having scraped content
        website_data = self.scrape.get("website", {})
        if website_data.get("about_text"):
            score += 2
        if website_data.get("services"):
            score += 1

        self.scores["online_presence"] = min(score, 15)

    def _score_company_maturity(self):
        """Score based on company age, size, formal structure."""
        score = 0

        size = self.extra.get("company_size", "")
        founded = self.extra.get("founded", "")
        has_website = bool(self.scrape.get("website", {}).get("url"))

        if has_website:
            score += 5
        if founded:
            # Newer companies are often more open to new suppliers
            try:
                year = int(str(founded)[:4])
                if 2020 <= year <= 2025:
                    score += 8
                    self.insights.append(f"Recently established ({year}) — open to new suppliers")
                elif year >= 2010:
                    score += 5
                else:
                    score += 3
            except ValueError:
                score += 3

        if size and any(s in str(size).lower() for s in ["2-10", "11-50", "small"]):
            score += 2
            self.insights.append("Small/medium size — faster decision cycle")

        self.scores["company_maturity"] = min(score, 15)

    def _score_activity(self):
        """Score based on recent activity signals."""
        score = 0

        ig = self.scrape.get("instagram", {})
        if ig.get("found"):
            post_count = ig.get("post_count", 0)
            if post_count > 100:
                score += 10
                self.insights.append(f"Active on Instagram ({post_count}+ posts)")
            elif post_count > 10:
                score += 6
            else:
                score += 2

        # Check if extra info indicates recent activity
        if self.extra.get("recent_post"):
            score += 3
            self.insights.append("Recent social media activity detected")
        if self.extra.get("trade_show_participation"):
            score += 2
            self.insights.append("Trade show participation found")

        self.scores["activity_signal"] = min(score, 15)

    def _recommend(self):
        """Generate actionable recommendation based on grade."""
        company = self.search.get("company", "this company")

        if self.grade == "A":
            return (
                f"PRIORITY / 优先联系: {company} is a high-value prospect. "
                "Customize outreach message with specific findings. "
                "Use personalized LinkedIn note AND follow with email within 24h. "
                "Assign to immediate follow-up queue."
            )
        elif self.grade == "B":
            return (
                f"WORTH IT / 值得开发: {company} has potential. "
                "Use template message with 1-2 personalized touches. "
                "Connect on LinkedIn first; email only if no response in 5 days."
            )
        else:
            return (
                f"LOW PRIORITY / 低优先级: {company} has limited signals. "
                "Batch-add without note, or skip. "
                "Revisit if new information surfaces."
            )
