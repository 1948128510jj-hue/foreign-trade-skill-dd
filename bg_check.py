#!/usr/bin/env python3
"""bg_check.py  Foreign Trade Prospect Background Check CLI

Usage:
    python bg_check.py "Company Name" COUNTRY [OPTIONS]

Arguments:
    company_name    Company name to research (quote if multi-word)
    country         Country code: TR=Turkey, US=USA, DE=Germany, CN=China

Options:
    --industry, -i  Industry: dental, bjd, designer_toys, manufacturing [default: auto-detect]
    --report, -r    Output PDF report path [default: Desktop/<Company>_背调报告.pdf]
    --json          Output JSON to stdout instead of PDF
    --verbose, -v   Show detailed progress
    --timeout       Search timeout per query in seconds [default: 15]

Examples:
    python bg_check.py "VOGUE DENTAL LAB" TR -i dental
    python bg_check.py "ABC Studio" US -i bjd --json
    python bg_check.py "XYZ Toys" US --verbose
"""

import sys
import os
import json
import argparse
import time

# Add parent to path for direct script execution
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bg_core import (
    ProspectSearcher,
    scrape_website,
    scrape_linkedin_company,
    check_instagram,
    ProspectScorer,
    generate_report,
)

# Country mapping
COUNTRIES = {
    "TR": "Turkey",
    "US": "USA",
    "DE": "Germany",
    "FR": "France",
    "UK": "United Kingdom",
    "IT": "Italy",
    "ES": "Spain",
    "CN": "China",
    "JP": "Japan",
    "KR": "South Korea",
    "BR": "Brazil",
    "AE": "UAE",
}

INDUSTRIES = ["dental", "bjd", "designer_toys", "manufacturing", "general"]


def main():
    parser = argparse.ArgumentParser(
        description="Foreign Trade Prospect Background Check / 外贸客户背调工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python bg_check.py "VOGUE DENTAL LAB" TR -i dental
  python bg_check.py "ABC Studio" US -i bjd --json
  python bg_check.py "XYZ Mecha" US --verbose
        """,
    )
    parser.add_argument("company", help="Company name to research / 公司名")
    parser.add_argument("country", help="Country code (TR/US/DE/...)/ 国家代码")
    parser.add_argument("-i", "--industry", choices=INDUSTRIES, default="general",
                        help="Industry / 行业 [default: general]")
    parser.add_argument("-r", "--report", help="Output PDF path / 输出PDF路径")
    parser.add_argument("--json", action="store_true", help="Output JSON to stdout")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("--timeout", type=int, default=15, help="Search timeout (sec)")
    parser.add_argument("--extra-title", help="Manual: job title / 手动指定职位")
    parser.add_argument("--extra-founded", help="Manual: founded year / 手动指定成立年份")
    parser.add_argument("--extra-size", help="Manual: company size / 手动指定公司规模")
    parser.add_argument("--extra-printer", choices=["yes", "no", "unknown"],
                        default="unknown", help="Manual: has 3D printer / 手动指定是否有3D打印机")

    args = parser.parse_args()

    company = args.company
    country_code = args.country.upper()
    country_full = COUNTRIES.get(country_code, args.country)
    industry = args.industry

    if args.verbose:
        print(f"Researching: {company}")
        print(f"   Country: {country_full} ({country_code})")
        print(f"   Industry: {industry}")
        print()

    #  Phase 1: Multi-source Search 
    if args.verbose:
        print("[1/4] Searching web, LinkedIn, social media...")
    t0 = time.time()
    searcher = ProspectSearcher(company, country_full, industry)
    search_data = searcher.run_all()

    summary = search_data.get("summary", {})
    if args.verbose:
        print(f"   Website: {'YES' if summary.get('found_website') else 'NO'}")
        print(f"   LinkedIn: {'YES' if summary.get('found_linkedin') else 'NO'}")
        print(f"   Instagram: {'YES' if summary.get('found_instagram') else 'NO'}")
        print(f"   3D Printer mention: {'YES' if summary.get('has_3d_printer_mention') else 'NO'}")

    #  Phase 2: Deep Scrape 
    if args.verbose:
        print("[2/4] Scraping website and social profiles...")
    scrape_data = {}

    # Try to scrape website
    if summary.get("possible_website_urls"):
        url = summary["possible_website_urls"][0]
        if args.verbose:
            print(f"   Scraping: {url}")
        scrape_data["website"] = scrape_website(url)
    else:
        scrape_data["website"] = {"error": "No website found"}

    # Try LinkedIn
    if summary.get("possible_linkedin_urls"):
        li_url = summary["possible_linkedin_urls"][0]
        if args.verbose:
            print(f"   Scraping LinkedIn: {li_url}")
        scrape_data["linkedin"] = scrape_linkedin_company(li_url)

    # Try Instagram
    if summary.get("possible_instagram_urls"):
        ig = summary["possible_instagram_urls"][0]
        if args.verbose:
            print(f"   Checking Instagram: {ig}")
        scrape_data["instagram"] = check_instagram(ig)

    #  Phase 3: Scoring 
    if args.verbose:
        print("[3/4] Scoring prospect...")
    extra_info = {
        "industry": industry,
        "title": args.extra_title or "",
        "founded": args.extra_founded or "",
        "company_size": args.extra_size or "",
        "has_3d_printer": True if args.extra_printer == "yes" else (
            False if args.extra_printer == "no" else None
        ),
    }
    scorer = ProspectScorer(search_data, scrape_data, extra_info)
    score_data = scorer.evaluate()

    if args.verbose:
        print(f"   Grade: {score_data['grade']} ({score_data['total_score']}/100)")

    #  Phase 4: Output 
    t1 = time.time()
    if args.verbose:
        print(f"[4/4] Generating output... ({t1-t0:.1f}s total)")

    if args.json:
        # JSON output
        output = {
            "company": company,
            "country": country_full,
            "industry": industry,
            "grade": score_data["grade"],
            "score": score_data["total_score"],
            "dimensions": score_data["dimension_scores"],
            "insights": score_data["insights"],
            "recommendation": score_data["recommendation"],
            "search_summary": summary,
            "scrape_data": {
                "website_equipment": scrape_data.get("website", {}).get("equipment_mentions", []),
                "website_services": scrape_data.get("website", {}).get("services", []),
                "instagram": {
                    "found": scrape_data.get("instagram", {}).get("found"),
                    "followers": scrape_data.get("instagram", {}).get("follower_count"),
                },
            },
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        # PDF report
        if args.report:
            pdf_path = args.report
        else:
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            safe_name = company.replace("/", "-").replace("\\", "-").replace(":", "-")[:80]
            pdf_path = os.path.join(desktop, f"{safe_name}_BG_Report.pdf")

        generate_report(company, country_full, industry, search_data, scrape_data, score_data, pdf_path)
        print(f"Report saved: {pdf_path}")
        print(f"   Grade: {score_data['grade']} ({score_data['total_score']}/100)")
        print(f"   {score_data['recommendation'][:100]}...")


if __name__ == "__main__":
    main()
