"""bg_core/scorer.py — Prospect scoring engine v0.2

Integrates 5 data sources:
1. 5-dimension base scoring (decision maker, equipment, presence, maturity, activity)
2. Red flag deductions (risk signals reduce score)
3. Buying signal bonuses (trigger events add score)
4. ICP (Ideal Customer Profile) matching
5. Risk-tiered payment & action recommendations

Output: 0-100 score → A/B/C grade → risk tier → payment recommendation
"""


class ProspectScorer:
    """Score a prospect using multi-source intelligence."""

    # ─── Base Dimensions v0.2 (weights adjusted for signal integration) ───
    DIMENSIONS = {
        "decision_maker": {"weight": 15, "label": "Decision Maker / 决策权"},
        "has_equipment": {"weight": 20, "label": "Has 3D Printing Equipment / 有设备"},
        "online_presence": {"weight": 10, "label": "Online Presence / 线上存在"},
        "company_maturity": {"weight": 10, "label": "Company Maturity / 公司成熟度"},
        "activity_signal": {"weight": 10, "label": "Activity Signals / 活跃度"},
    }

    # New v0.2 dimensions
    ICP_DIMENSIONS = {
        "industry_match": {"weight": 10, "label": "Industry ICP Match / 行业匹配"},
        "geo_match": {"weight": 5, "label": "Geography Match / 区域匹配"},
        "reachability": {"weight": 5, "label": "Reachability / 可达性"},
    }

    # Industry context multipliers
    INDUSTRY_BONUS = {
        "dental": 5, "bjd": 3, "designer_toys": 3,
        "manufacturing": 2, "general": 0, "unknown": 0,
    }

    # Risk tier → payment terms
    RISK_TIERS = {
        "A": {"max_score": 100, "payment_en": "OA/LC — flexible payment terms",
              "payment_cn": "OA/LC — 可开放灵活付款条件", "sample": "Free sample"},
        "B": {"max_score": 69, "payment_en": "50% advance + 50% before shipment",
              "payment_cn": "50%预付 + 50%发货前", "sample": "Customer pays shipping"},
        "C": {"max_score": 0, "payment_en": "100% T/T in advance",
              "payment_cn": "100%前T/T", "sample": "Decline or paid sample"},
    }

    def __init__(self, search_data, scrape_data, extra_info=None,
                 redflag_data=None, signal_data=None, verify_data=None):
        self.search = search_data
        self.scrape = scrape_data or {}
        self.extra = extra_info or {}
        self.redflags = redflag_data or {}
        self.signals = signal_data or {}
        self.verify = verify_data or {}
        self.scores = {}
        self.insights = []
        self.warnings = []

    # ═══════════════════════════════════════════════
    # Main evaluate
    # ═══════════════════════════════════════════════
    def evaluate(self):
        """Run full multi-source scoring pipeline."""
        # 1. Base dimensions
        self._score_decision_maker()
        self._score_equipment()
        self._score_online_presence()
        self._score_company_maturity()
        self._score_activity()

        # 2. ICP matching
        self._score_icp()

        # 3. Buying signal bonus
        self._apply_signals()

        # 4. Red flag deductions
        self._apply_redflags()

        # 5. Industry bonus
        industry = self.extra.get("industry", "unknown")
        bonus = self.INDUSTRY_BONUS.get(industry, 0)
        self.scores["industry_bonus"] = bonus
        if bonus:
            self.insights.append(f"Industry bonus: +{bonus} ({industry})")

        # 6. Calculate total
        self.total = sum(self.scores.values())
        self.total = max(0, min(100, self.total))

        # 7. Grade
        if self.total >= 70:
            self.grade = "A"
        elif self.total >= 50:
            self.grade = "B"
        else:
            self.grade = "C"

        # 8. Risk tier (inverse — red flags raise risk, signals lower it)
        total_redflag_weight = self.redflags.get("total_weight", 0)
        total_signal_score = self.signals.get("total_signal_score", 0)
        risk_score = total_redflag_weight - total_signal_score

        if risk_score >= 30:
            risk_tier = "C"
        elif risk_score >= 15:
            risk_tier = "B"
        else:
            risk_tier = "A"

        tier_info = self.RISK_TIERS[risk_tier]

        return {
            "total_score": self.total,
            "grade": self.grade,
            "risk_tier": risk_tier,
            "dimension_scores": self._build_dimension_report(),
            "icp_scores": {
                dim: {"score": self.scores.get(dim, 0), "max": d["weight"], "label": d["label"]}
                for dim, d in self.ICP_DIMENSIONS.items()
            },
            "signal_score": total_signal_score,
            "redflag_score": total_redflag_weight,
            "insights": self.insights,
            "warnings": self.warnings,
            "recommendation": self._recommend(),
            "payment_recommendation": {
                "en": tier_info["payment_en"],
                "cn": tier_info["payment_cn"],
            },
            "sample_policy": tier_info["sample"],
        }

    # ═══════════════════════════════════════════════
    # Base scoring dimensions
    # ═══════════════════════════════════════════════
    def _score_decision_maker(self):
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
                score = 15
                self.insights.append(f"Decision maker: title contains '{t}'")
                break
        if score == 0:
            sr = ["specialist", "technician", "engineer", "designer", "artist"]
            for r in sr:
                if r in combined:
                    score = 7
                    self.insights.append(f"Influencer role: '{r}'")
                    break
        if score == 0:
            score = 3
            self.insights.append("Decision authority unknown")
        self.scores["decision_maker"] = score

    def _score_equipment(self):
        score = 0
        summary = self.search.get("summary", {})
        equipment = self.scrape.get("website", {}).get("equipment_mentions", [])

        if summary.get("has_3d_printer_mention"):
            score += 10
            self.insights.append("3D printing mentioned in search results")
        high_val = ["3D Printing", "Resin 3D Printer", "DLP", "LCD", "SLA"]
        mid_val = ["CAD/CAM", "CNC/Milling", "Laser/Zirconium"]
        for eq in equipment:
            if any(h in eq for h in high_val):
                score += 10
                self.insights.append(f"Equipment: {eq}")
                break
            elif any(m in eq for m in mid_val):
                score += 6
                self.insights.append(f"Equipment: {eq}")
        if self.extra.get("has_3d_printer") is True:
            score = 20
            self.insights.append("3D printer confirmed")
        self.scores["has_equipment"] = min(score, 20)

    def _score_online_presence(self):
        score = 0
        s = self.search.get("summary", {})
        if s.get("found_website"): score += 5
        if s.get("found_linkedin"): score += 3
        if s.get("found_instagram"): score += 1
        if s.get("found_facebook"): score += 1
        wd = self.scrape.get("website", {})
        if wd.get("about_text"): score += 1
        if wd.get("services"): score += 1
        self.scores["online_presence"] = min(score, 10)

    def _score_company_maturity(self):
        score = 0
        founded = self.extra.get("founded", "")
        has_web = bool(self.scrape.get("website", {}).get("url"))
        if has_web: score += 4
        if founded:
            try:
                y = int(str(founded)[:4])
                if 2020 <= y <= 2025:
                    score += 6
                    self.insights.append(f"New company ({y}) — open to new suppliers")
                elif y >= 2010:
                    score += 4
                else:
                    score += 2
            except ValueError:
                score += 2
        size = self.extra.get("company_size", "")
        if size and any(x in str(size).lower() for x in ["2-10", "11-50", "small"]):
            score += 1
        self.scores["company_maturity"] = min(score, 10)

    def _score_activity(self):
        score = 0
        ig = self.scrape.get("instagram", {})
        if ig.get("found"):
            pc = ig.get("post_count", 0)
            if pc > 100: score += 7
            elif pc > 10: score += 4
            else: score += 2
        if self.extra.get("recent_post"): score += 2
        if self.extra.get("trade_show_participation"): score += 1
        self.scores["activity_signal"] = min(score, 10)

    # ═══════════════════════════════════════════════
    # ICP scoring
    # ═══════════════════════════════════════════════
    def _score_icp(self):
        industry = self.extra.get("industry", "general")
        target_industries = ["dental", "bjd", "designer_toys"]
        if industry in target_industries:
            self.scores["industry_match"] = 10
            self.insights.append(f"Industry matches target ICP: {industry}")
        elif industry == "manufacturing":
            self.scores["industry_match"] = 6
        else:
            self.scores["industry_match"] = 3

        country = self.search.get("country", "")
        target_countries = ["Turkey", "USA", "Germany", "France", "UK", "Italy"]
        if any(c in country for c in target_countries):
            self.scores["geo_match"] = 5
        else:
            self.scores["geo_match"] = 2

        # Reachability: website + any social = reachable
        s = self.search.get("summary", {})
        reachable = s.get("found_website") or s.get("found_linkedin") or s.get("found_instagram")
        self.scores["reachability"] = 5 if reachable else 1

    # ═══════════════════════════════════════════════
    # Signals & Red Flags
    # ═══════════════════════════════════════════════
    def _apply_signals(self):
        """Apply buying signal bonus (up to +15)."""
        sig_score = self.signals.get("total_signal_score", 0)
        bonus = min(15, sig_score // 2)
        self.scores["buying_signals"] = bonus
        if bonus > 0:
            self.insights.append(f"Buying signals detected: +{bonus}")
            strongest = self.signals.get("strongest_signal", {})
            if strongest:
                self.insights.append(f"Best hook: {strongest.get('text', '')}")

    def _apply_redflags(self):
        """Apply red flag deductions (up to -30)."""
        rf_weight = self.redflags.get("total_weight", 0)
        deduction = min(30, rf_weight)
        self.scores["redflag_penalty"] = -deduction
        if deduction > 0:
            self.warnings.append(f"{self.redflags.get('critical_count', 0)} critical, "
                               f"{self.redflags.get('high_count', 0)} high flags triggered")
            for flag in self.redflags.get("flags", []):
                self.warnings.append(f"[{flag['severity']}] {flag['label_en']}")

    # ═══════════════════════════════════════════════
    # Output
    # ═══════════════════════════════════════════════
    def _build_dimension_report(self):
        dims = {}
        for dim, d in self.DIMENSIONS.items():
            dims[dim] = {"score": self.scores.get(dim, 0), "max": d["weight"], "label": d["label"]}
        # Add bonus/deduction dimensions
        dims["buying_signals"] = {"score": self.scores.get("buying_signals", 0), "max": 15,
                                   "label": "Buying Signals / 购买信号 (bonus)"}
        dims["redflag_penalty"] = {"score": self.scores.get("redflag_penalty", 0), "max": 0,
                                    "label": "Red Flags / 风险预警 (deduction)"}
        dims["industry_bonus"] = {"score": self.scores.get("industry_bonus", 0), "max": 5,
                                   "label": "Industry Bonus / 行业加成"}
        return dims

    def _recommend(self):
        company = self.search.get("company", "this company")
        rf_level = self.redflags.get("risk_level", "low")

        if self.grade == "A":
            base = (f"PRIORITY / 优先联系: {company} is high-value. "
                    "Customize outreach with specific findings. LinkedIn note + email within 24h.")
        elif self.grade == "B":
            base = (f"WORTH IT / 值得开发: {company} has potential. "
                    "Template message with 1-2 personal touches. LinkedIn first, email after 5d.")
        else:
            base = (f"LOW PRIORITY / 低优先级: {company} has limited signals. "
                    "Batch-add without note, or skip. Revisit later.")

        if rf_level in ("critical", "high"):
            base += f" RISK ALERT: {rf_level.upper()} risk — verify thoroughly before any commitment."
        return base
