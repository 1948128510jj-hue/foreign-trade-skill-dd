#!/usr/bin/env python3
"""bg_check.py v0.2 — Foreign Trade Prospect Background Check CLI

Usage:
    python bg_check.py "Company Name" COUNTRY [OPTIONS]

New in v0.2: Red flag detection, buying signals, domain verification,
risk tier assessment, payment recommendations.

Examples:
    python bg_check.py "VOGUE DENTAL LAB" TR -i dental --email info@voguedental.com
    python bg_check.py "ABC Studio" US -i bjd --json
    python bg_check.py "XYZ Toys" US -i designer_toys -v --extra-founded 2020
"""

import sys, os, json, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bg_core import (
    ProspectSearcher, scrape_website, scrape_linkedin_company, check_instagram,
    ProspectScorer, generate_report, RedFlagChecker, SignalDetector,
    ProspectVerifier,
)

COUNTRIES = {
    "TR": "Turkey", "US": "USA", "DE": "Germany", "FR": "France",
    "UK": "United Kingdom", "IT": "Italy", "ES": "Spain", "CN": "China",
    "JP": "Japan", "KR": "South Korea", "BR": "Brazil", "AE": "UAE",
}
INDUSTRIES = ["dental", "bjd", "designer_toys", "manufacturing", "general"]


def main():
    parser = argparse.ArgumentParser(
        description="Foreign Trade Prospect Background Check v0.2 / 外贸客户背调工具",
        epilog="github.com/1948128510jj-hue/foreign-trade-skill-dd",
    )
    parser.add_argument("company", nargs="?", help="Company name / 公司名 (optional if --config used)")
    parser.add_argument("country", nargs="?", help="Country code / 国家代码 (TR/US/DE/...) (optional if --config used)")
    parser.add_argument("-i", "--industry", choices=INDUSTRIES, default="general")
    parser.add_argument("--config", help="JSON config file path (bypasses bash encoding issues)")
    parser.add_argument("-r", "--report", help="Output PDF path")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--timeout", type=int, default=15)
    parser.add_argument("--email", help="Contact email for verification")
    parser.add_argument("--website", help="Company website URL")
    parser.add_argument("--extra-title", help="Manual: job title")
    parser.add_argument("--extra-founded", help="Manual: founded year")
    parser.add_argument("--extra-size", help="Manual: company size")
    parser.add_argument("--extra-printer", choices=["yes", "no", "unknown"], default="unknown")

    args = parser.parse_args()

    # Load config (JSON or CLI)
    cfg = {}
    if args.config:
        with open(args.config, 'r', encoding='utf-8') as f:
            cfg = json.load(f)

    # Merge: CLI overrides config
    company = args.company or cfg.get("company", "")
    country_code = args.country or cfg.get("country", "")
    # industry: config trumps default, CLI trumps config
    industry = cfg.get("industry") or args.industry or "general"
    email = args.email or cfg.get("email", "")
    website = args.website or cfg.get("website", "")
    report_name = cfg.get("report_name", "")  # config-only, for clean filename
    for key in ["extra_title", "extra_founded", "extra_size", "extra_printer"]:
        cli_val = getattr(args, key, None) or ""
        cfg_val = cfg.get(key, "")
        if not cli_val and cfg_val:
            setattr(args, key, cfg_val)

    if not company or not country_code:
        parser.error("company and country required (args or --config)")

    country_full = COUNTRIES.get(country_code.upper(), country_code)
    industry = industry or "general"

    if args.verbose:
        print(f"Researching: {company}")
        print(f"  Country: {country_full} | Industry: {industry}")
        if email: print(f"  Email: {email}")
        if website: print(f"  Website: {website}")

    # Phase 1: Search
    if args.verbose: print("[1/5] Searching web...")
    t0 = time.time()
    searcher = ProspectSearcher(company, country_full, industry)
    search_data = searcher.run_all()

    # Phase 2: Scrape
    if args.verbose: print("[2/5] Scraping website & social...")
    scrape_data = {}
    website_url = website
    if not website_url:
        urls = search_data.get("summary", {}).get("possible_website_urls", [])
        if urls: website_url = urls[0]
    if website_url:
        scrape_data["website"] = scrape_website(website_url)
    li_urls = search_data.get("summary", {}).get("possible_linkedin_urls", [])
    if li_urls:
        scrape_data["linkedin"] = scrape_linkedin_company(li_urls[0])
    ig_urls = search_data.get("summary", {}).get("possible_instagram_urls", [])
    if ig_urls:
        scrape_data["instagram"] = check_instagram(ig_urls[0])

    # Phase 3: Verify (NEW)
    if args.verbose: print("[3/5] Verifying identity...")
    verifier = ProspectVerifier(company, country_full,
                                website_url=website_url,
                                email=email)
    verify_data = verifier.run_all()

    # Phase 4: Signals & Red Flags (NEW)
    if args.verbose: print("[4/5] Detecting signals & red flags...")
    sig_detector = SignalDetector(search_data, scrape_data)
    signal_data = sig_detector.detect_all()
    rf_checker = RedFlagChecker(search_data, scrape_data, verify_data)
    redflag_data = rf_checker.check_all()

    # Phase 5: Score & Report
    if args.verbose: print("[5/5] Scoring & generating report...")
    extra_info = {
        "industry": industry, "title": args.extra_title or "",
        "founded": args.extra_founded or "", "company_size": args.extra_size or "",
        "has_3d_printer": True if args.extra_printer == "yes" else (
            False if args.extra_printer == "no" else None),
    }
    scorer = ProspectScorer(search_data, scrape_data, extra_info, redflag_data, signal_data, verify_data)
    score_data = scorer.evaluate()

    elapsed = time.time() - t0

    if args.json:
        output = {
            "company": company, "country": country_full, "industry": industry,
            "grade": score_data["grade"], "total_score": score_data["total_score"],
            "risk_tier": score_data["risk_tier"],
            "dimensions": score_data["dimension_scores"],
            "insights": score_data["insights"],
            "warnings": score_data["warnings"],
            "recommendation": score_data["recommendation"],
            "payment": score_data["payment_recommendation"],
            "sample_policy": score_data["sample_policy"],
            "red_flags": {"count": redflag_data.get("total_weight", 0),
                         "risk_level": redflag_data.get("risk_level", "low"),
                         "flags": [{"id": f["id"], "severity": f["severity"],
                                    "label": f["label_en"]} for f in redflag_data.get("flags", [])]},
            "buying_signals": {"score": signal_data.get("total_signal_score", 0),
                              "strongest": signal_data.get("strongest_signal", {})},
            "verification": {"trust_score": verify_data.get("trust_score", 0),
                            "red_flags": verify_data.get("red_flags", [])},
            "elapsed_sec": round(elapsed, 1),
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        # ASCII-safe filename (strip non-ASCII to avoid encoding issues)
        import unicodedata
        safe_name = ""
        for ch in company.replace("/", "-").replace("\\", "-").replace(":", "-"):
            if ord(ch) < 128:
                safe_name += ch
            else:
                safe_name += "_"
        safe_name = safe_name.strip("_").replace("__", "_")[:80] or "Prospect"
        # Allow config to specify report name, or use safe ASCII name
        final_name = report_name or safe_name
        pdf_path = args.report or os.path.join(desktop, f"{final_name}_BG_Report.pdf")
        generate_report(company, country_full, industry, search_data,
                       scrape_data, score_data, pdf_path,
                       redflag_data=redflag_data, signal_data=signal_data,
                       verify_data=verify_data)
        print(f"Report: {pdf_path}")
        print(f"Grade: {score_data['grade']} ({score_data['total_score']}/100) | "
              f"Risk: {score_data['risk_tier']} | Time: {elapsed:.1f}s")
        if redflag_data.get("flags"):
            print(f"Red Flags: {len(redflag_data['flags'])} ({redflag_data['risk_level']} risk)")
        if signal_data.get("total_signal_score", 0) > 0:
            print(f"Buying Signals: +{signal_data['total_signal_score']}")
        print(f"Payment: {score_data['payment_recommendation']['en']}")


if __name__ == "__main__":
    main()
