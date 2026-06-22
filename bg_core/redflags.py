"""bg_core/redflags.py — Risk red flag detection.

Standard 10-point red flag checklist for foreign trade prospects.
Based on industry best practices from Tendata, Grandec, Pintreel, and SINOSURE.

Red flags are weighted by severity:
- Critical (15 pts): Dealbreaker signals
- High (10 pts): Serious concerns, needs investigation
- Medium (5 pts): Caution, verify before proceeding
"""

import re

# ─── Red Flag Definitions ───
RED_FLAGS = [
    # Critical — dealbreaker signals
    {
        "id": "free_email",
        "label_en": "Uses free email (Gmail/Yahoo/etc) but claims to be a company",
        "label_cn": "使用免费邮箱但声称是公司",
        "severity": "high",
        "weight": 10,
        "check": "auto",  # checked by verifier
    },
    {
        "id": "domain_no_resolve",
        "label_en": "Company domain does not resolve / fake website",
        "label_cn": "公司域名无法解析/假网站",
        "severity": "critical",
        "weight": 15,
        "check": "auto",
    },
    {
        "id": "domain_too_new",
        "label_en": "Domain registered less than 2 years ago",
        "label_cn": "域名注册不足2年",
        "severity": "high",
        "weight": 10,
        "check": "auto",
    },
    {
        "id": "no_web_history",
        "label_en": "No Wayback Machine history — possible fly-by-night",
        "label_cn": "无网站历史存档 — 可能为短期操作",
        "severity": "medium",
        "weight": 5,
        "check": "auto",
    },

    # High — serious concerns
    {
        "id": "no_online_presence",
        "label_en": "Zero online presence — no website, LinkedIn, or social media",
        "label_cn": "完全没有线上存在 — 无官网/LinkedIn/社媒",
        "severity": "high",
        "weight": 10,
        "check": "auto",
    },
    {
        "id": "scam_complaints",
        "label_en": "Google search reveals scam/fraud complaints",
        "label_cn": "搜索发现诈骗/欺诈投诉",
        "severity": "critical",
        "weight": 15,
        "check": "keyword",  # keyword-based detection
        "keywords": ["scam", "fraud", "complaint", "fake", "cheat", "liar", "warning",
                     "beware", "blacklist", "rip off", "rip-off", "lawsuit", "stole"],
    },
    {
        "id": "no_decision_maker",
        "label_en": "Contact person has no purchasing authority",
        "label_cn": "联系人无采购决策权",
        "severity": "medium",
        "weight": 5,
        "check": "manual",
    },
    {
        "id": "price_only_inquiry",
        "label_en": "Inquiry focuses only on price, ignores product specs",
        "label_cn": "询盘只问价格不关心产品规格",
        "severity": "high",
        "weight": 10,
        "check": "manual",
    },

    # Medium — caution
    {
        "id": "address_virtual",
        "label_en": "Registered address appears to be virtual office or residential",
        "label_cn": "注册地址疑似虚拟办公室或住宅",
        "severity": "medium",
        "weight": 5,
        "check": "manual",
    },
    {
        "id": "frequent_supplier_change",
        "label_en": "Frequent supplier changes detected (>1x/year)",
        "label_cn": "检测到频繁更换供应商（>1次/年）",
        "severity": "medium",
        "weight": 5,
        "check": "manual",
    },
]


class RedFlagChecker:
    """Check prospect for standard red flags."""

    def __init__(self, search_data, scrape_data, verify_data=None, manual_flags=None):
        """
        Args:
            search_data: dict from ProspectSearcher.run_all()
            scrape_data: dict from scrapers
            verify_data: dict from ProspectVerifier.run_all()
            manual_flags: list of red flag IDs manually observed
        """
        self.search = search_data
        self.scrape = scrape_data
        self.verify = verify_data or {}
        self.manual_flags = manual_flags or []

        # Build text corpus for keyword checks
        all_text = ""
        searches = search_data.get("searches", {})
        for key, results in searches.items():
            for r in results:
                all_text += r.get("title", "") + " " + r.get("snippet", "") + " "
        self.corpus = all_text.lower()

    def check_all(self):
        """Run all red flag checks.

        Returns dict with:
        - flags: list of triggered flags
        - total_weight: sum of triggered flag weights
        - risk_level: low/medium/high/critical
        - summary_en: English summary
        - summary_cn: Chinese summary
        """
        triggered = []

        for flag in RED_FLAGS:
            check = flag["check"]
            triggered_flag = None

            if check == "auto":
                triggered_flag = self._check_auto(flag)
            elif check == "keyword":
                triggered_flag = self._check_keyword(flag)
            elif check == "manual":
                if flag["id"] in self.manual_flags:
                    triggered_flag = dict(flag)

            if triggered_flag:
                triggered.append(triggered_flag)

        total_weight = sum(f["weight"] for f in triggered)
        critical_count = sum(1 for f in triggered if f["severity"] == "critical")
        high_count = sum(1 for f in triggered if f["severity"] == "high")

        # Risk level
        if critical_count >= 2 or total_weight >= 30:
            risk_level = "critical"
        elif critical_count >= 1 or high_count >= 2 or total_weight >= 20:
            risk_level = "high"
        elif high_count >= 1 or total_weight >= 10:
            risk_level = "medium"
        else:
            risk_level = "low"

        return {
            "flags": triggered,
            "total_weight": total_weight,
            "critical_count": critical_count,
            "high_count": high_count,
            "risk_level": risk_level,
            "summary_en": self._summarize(triggered, risk_level, "en"),
            "summary_cn": self._summarize(triggered, risk_level, "cn"),
        }

    def _check_auto(self, flag):
        """Auto-check red flags from verifier data."""
        flag_id = flag["id"]

        if flag_id == "free_email":
            email_check = self.verify.get("email_check", {})
            if email_check.get("warning") and not email_check.get("is_corporate"):
                return dict(flag)
        elif flag_id == "domain_no_resolve":
            domain_check = self.verify.get("domain_check", {})
            if domain_check.get("is_new") and domain_check.get("age_years") is None:
                return dict(flag)
        elif flag_id == "domain_too_new":
            domain_check = self.verify.get("domain_check", {})
            if domain_check.get("is_new"):
                return dict(flag)
        elif flag_id == "no_web_history":
            wayback = self.verify.get("wayback_check", {})
            if not wayback.get("has_history"):
                return dict(flag)
        elif flag_id == "no_online_presence":
            summary = self.search.get("summary", {})
            has_anything = (summary.get("found_website") or summary.get("found_linkedin")
                          or summary.get("found_instagram") or summary.get("found_facebook"))
            if not has_anything:
                return dict(flag)

        return None

    def _check_keyword(self, flag):
        """Check for keyword-based red flags in search corpus."""
        keywords = flag.get("keywords", [])
        matches = []
        for kw in keywords:
            if kw.lower() in self.corpus:
                matches.append(kw)
        if matches:
            result = dict(flag)
            result["matched_keywords"] = matches
            return result
        return None

    def _summarize(self, flags, risk_level, lang):
        """Generate risk summary."""
        if lang == "cn":
            levels = {"critical": "严重", "high": "高", "medium": "中", "low": "低"}
            if not flags:
                return "未发现重大风险信号"
            return f"风险等级: {levels.get(risk_level, risk_level)} | 触发 {len(flags)} 项预警 | 总权重 {sum(f['weight'] for f in flags)}"
        else:
            if not flags:
                return "No significant risk signals detected"
            return f"Risk Level: {risk_level.upper()} | {len(flags)} flags triggered | Weight {sum(f['weight'] for f in flags)}"
