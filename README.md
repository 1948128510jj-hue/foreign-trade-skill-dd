# foreign-trade-skill-dd / 外贸背调工具

**Multi-source automated prospect background check tool for foreign trade B2B sales.**

Input a company name + country → 30 seconds → A/B/C graded report with personalized outreach templates.

---

## Features / 功能

- **Multi-source search** — Bing web, LinkedIn, Instagram, Facebook (concurrent)
- **Website scraping** — Extract equipment, services, about info
- **Intelligent scoring** — 5-dimension 100-point scale → A/B/C grade
- **Bilingual PDF report** — Chinese + English, ready to read
- **Outreach templates** — Matched to industry, country, language, and grade

---

## Quick Start / 快速开始

### Install / 安装

```bash
git clone https://github.com/1948128510jj-hue/foreign-trade-skill-dd.git
cd foreign-trade-skill-dd
pip install -r requirements.txt
```

### Usage / 使用

```bash
# Basic — PDF report to Desktop
python bg_check.py "VOGUE DENTAL LAB" TR -i dental

# With manual hints (improves accuracy)
python bg_check.py "VOGUE DENTAL LAB" TR -i dental \
    --extra-title "Owner" \
    --extra-founded 2023 \
    --extra-printer yes

# JSON output
python bg_check.py "ABC Studio" US -i bjd --json

# Verbose mode
python bg_check.py "XYZ Toys" US -i designer_toys -v

# Custom report path
python bg_check.py "Some Lab" TR -i dental -r "D:/Reports/myreport.pdf"
```

### Options / 参数

| Flag | Description |
|------|-------------|
| `company` | Company name (required) |
| `country` | Country code: TR, US, DE, FR, UK, IT, ES, CN, JP, KR, BR, AE |
| `-i, --industry` | dental / bjd / designer_toys / manufacturing / general |
| `-r, --report` | Custom PDF output path |
| `--json` | Output JSON to stdout |
| `-v, --verbose` | Show detailed progress |
| `--extra-title` | Manual: job title hint |
| `--extra-founded` | Manual: founded year hint |
| `--extra-size` | Manual: company size hint |
| `--extra-printer` | Manual: has 3D printer? (yes/no/unknown) |

---

## Scoring System / 评分体系

| Dimension | Weight | What It Checks |
|-----------|:------:|----------------|
| Decision Maker / 决策权 | 25 | Owner, CEO, Founder, Director titles |
| Has Equipment / 有设备 | 30 | 3D printer, CAD/CAM, CNC mentions |
| Online Presence / 线上存在 | 15 | Website, LinkedIn, Instagram, Facebook |
| Company Maturity / 公司成熟度 | 15 | Founded year, company size, formal structure |
| Activity Signals / 活跃度 | 15 | Social media posts, trade show participation |

**Grades:** A ≥ 70 ｜ 50 ≤ B < 70 ｜ C < 50

---

## Architecture / 架构

```
foreign-trade-skill-dd/
├── bg_check.py          # CLI entry point
├── bg_core/
│   ├── __init__.py      # Package init, exports
│   ├── searcher.py      # Multi-source web search (Bing + concurrent)
│   ├── scraper.py       # Website/LinkedIn/Instagram content extraction
│   ├── scorer.py        # 5-dimension A/B/C grading engine
│   ├── reporter.py      # Bilingual PDF report generation
│   └── templates.py     # Outreach message templates by profile
├── requirements.txt     # reportlab >= 4.0
├── LICENSE              # MIT
└── README.md            # This file
```

---

## Example Output / 输出示例

```
$ python bg_check.py "VOGUE DENTAL LAB" TR -i dental -v

🔍 Researching: VOGUE DENTAL LAB
   Country: Turkey (TR)
   Industry: dental

[1/4] Searching web, LinkedIn, social media...
   Website: ✅
   LinkedIn: ✅
   Instagram: ✅
   3D Printer mention: ✅

[2/4] Scraping website and social profiles...
   Scraping: https://voguedental.com.tr
   Scraping LinkedIn: https://linkedin.com/company/vogue-dental-lab
   Checking Instagram: https://instagram.com/voguedental

[3/4] Scoring prospect...
   Grade: A (78/100)

[4/4] Generating output... (12.3s total)
✅ Report saved: C:/Users/.../Desktop/VOGUE DENTAL LAB_背调报告.pdf
   Grade: A (78/100)
   PRIORITY / 优先联系: high-value prospect. Customize outreach with specific findings...
```

---

## Compatibility / 兼容性

- **OS:** Windows 10+ (primary), macOS, Linux
- **Python:** 3.10+
- **Network:** Requires internet access for web search & scraping
- **Fonts:** Auto-detects Chinese fonts (msyh.ttc → simsun.ttc → simhei.ttf)

---

## Roadmap / 路线图

- [x] v0.1 — Bing search + website scraping + basic PDF report
- [ ] v0.2 — Google search support, batch mode, CRM integration
- [ ] v0.3 — LinkedIn login-based deep profile analysis
- [ ] v0.4 — Email finder integration (Hunter.io / Snov.io)
- [ ] v0.5 — Web UI dashboard

---

## License / 许可

MIT — see LICENSE file.

Built for RESIONE foreign trade team / 为 RESIONE 外贸团队打造.
