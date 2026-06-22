# foreign-trade-skill-dd / 外贸客户背调工具

**v0.2 — Multi-source automated prospect intelligence for B2B foreign trade.**

30 seconds from company name → A/B/C graded report with risk assessment, red flags, buying signals, and personalized outreach templates.

```
python bg_check.py "VOGUE DENTAL LAB" TR -i dental --email info@voguedental.com -v
```

---

## Table of Contents / 目录

1. [Features / 功能](#features)
2. [Quick Start / 快速开始](#quick-start)
3. [Usage Guide / 使用说明](#usage-guide)
4. [Scoring System / 评分体系](#scoring-system)
5. [Risk Flags / 风险预警](#risk-flags)
6. [Output Report / 报告说明](#output-report)
7. [Architecture / 架构](#architecture)
8. [Use Cases / 实战案例](#use-cases)
9. [FAQ / 常见问题](#faq)
10. [Roadmap / 路线图](#roadmap)

---

## Features / 功能

**v0.2 New:**
- 10-point red flag detection (scam signals, domain age, email validity)
- Buying signal detection (funding, hiring, competitor usage, trade shows)
- Domain WHOIS verification + Wayback Machine history
- Country-specific business registry lookup
- Risk tier-based payment terms recommendation
- ICP (Ideal Customer Profile) scoring

**Core (v0.1):**
- Multi-source concurrent search (8 angles via Bing)
- Website scraping (equipment, services, about info)
- LinkedIn / Instagram public profile analysis
- 5-dimension + signal + red flag + ICP integrated scoring
- Bilingual Chinese/English PDF report
- Outreach message templates by industry/country/grade/language

---

## Quick Start / 快速开始

### Requirements / 环境要求

- Python 3.10+
- Windows 10+ / macOS / Linux
- Internet connection
- `pip install reportlab` (auto-installed)

### Install / 安装

```bash
git clone https://github.com/1948128510jj-hue/foreign-trade-skill-dd.git
cd foreign-trade-skill-dd
pip install -r requirements.txt
```

### Basic Usage / 基本使用

```bash
# Simplest — PDF report to Desktop
python bg_check.py "Company Name" TR

# With industry targeting
python bg_check.py "VOGUE DENTAL LAB" TR -i dental

# With email verification (recommended)
python bg_check.py "VOGUE DENTAL LAB" TR -i dental \
    --email info@voguedental.com \
    --extra-founded 2023 \
    --extra-printer yes

# JSON output for integration
python bg_check.py "ABC Studio" US -i bjd --json

# Verbose + custom output path
python bg_check.py "XYZ Mecha" US -i designer_toys -v -r "D:/my_report.pdf"
```

---

## Usage Guide / 使用说明

### Command Arguments / 命令行参数

| Argument | Required | Description |
|----------|:--------:|-------------|
| `company` | YES | Company name (quote if multi-word) / 公司名（多词加引号） |
| `country` | YES | Country code: TR, US, DE, FR, UK, IT, ES, CN, JP, KR, BR, AE |
| `-i, --industry` | — | dental / bjd / designer_toys / manufacturing / general |
| `-r, --report` | — | Custom output PDF path / 自定义报告路径 |
| `--json` | — | Output JSON to stdout instead of PDF |
| `-v, --verbose` | — | Show detailed progress / 显示详细进度 |
| `--email` | — | Contact email for domain verification / 邮箱验证 |
| `--website` | — | Company website URL (if known) / 官网地址 |
| `--extra-title` | — | Manual: job title / 手动指定职位 |
| `--extra-founded` | — | Manual: founded year / 手动指定成立年份 |
| `--extra-size` | — | Manual: company size / 手动指定规模 |
| `--extra-printer` | — | Manual: has 3D printer? (yes/no/unknown) |

### Recommended Workflow / 推荐流程

```
1. 拿到公司名 → 跑 bg_check.py（30s）
2. 看报告评分 → A/B/C + Risk Tier
3. A级 → 定制话术，LinkedIn + Email 双线推进
4. B级 → 模板话术稍改，LinkedIn 先接触
5. C级 → 批量加不写note，或暂放
6. 背调完成 → 记录CRM → 开始开发
```

### Pro Tips / 高级技巧

1. **手动补充信息大幅提升准确度**：`--extra-founded` `--extra-title` `--extra-printer` 三个参数填了比不填好得多
2. **邮箱验证是识别骗子的最快方式**：免费邮箱声称是公司 → 直接高风险
3. **域名注册时间 < 2 年 → 自动触发风险预警**
4. **行业参数选对**：dental/bjd/designer_toys 会触发不同的话术匹配和行业加成
5. **JSON 模式可以接入你自己的 CRM 或自动化流程**

---

## Scoring System / 评分体系

### v0.2 Multi-Dimensional Scoring / 多维评分

| Dimension | Weight | What It Checks |
|-----------|:------:|----------------|
| Has Equipment / 有设备 | 20 | 3D printer, CAD/CAM, CNC mentions in website & search |
| Decision Maker / 决策权 | 15 | Owner, CEO, Founder, Director titles |
| Online Presence / 线上存在 | 10 | Website + LinkedIn + Instagram + Facebook |
| Company Maturity / 公司成熟度 | 10 | Founded year, company size, domain age |
| Activity Signals / 活跃度 | 10 | Social media posts, trade show participation |
| Buying Signals / 购买信号 | +15 | Funding, hiring, competitor usage (BONUS) |
| Red Flags / 风险预警 | -30 | Scam signals, fake domain, free email (DEDUCTION) |
| ICP Match / 行业匹配 | 10 | Industry alignment with target markets |
| Geo Match / 区域匹配 | 5 | Country in target regions |
| Industry Bonus / 行业加成 | 5 | Dental = +5, BJD/Toys = +3 |

**Grading: A >= 70 | 50 <= B < 70 | C < 50**

### Risk Tier → Action Matrix / 风控矩阵

| Risk | Criteria | Payment / 付款 | Sample / 样品 |
|------|----------|---------|--------|
| Low (A) | Clean, signals present | OA/LC — flexible | Free sample |
| Medium (B) | Some flags, limited history | 50% advance | Customer pays shipping |
| High (C) | Multiple red flags | 100% T/T advance | Decline or paid |

---

## Risk Flags / 风险预警

### 10 Standard Red Flags

| # | Flag | Severity | Auto/Manual |
|---|------|----------|:-----------:|
| 1 | Uses free email (Gmail/Yahoo) but claims to be a company | HIGH | Auto |
| 2 | Company domain does not resolve | CRITICAL | Auto |
| 3 | Domain registered < 2 years ago | HIGH | Auto |
| 4 | No Wayback Machine history | MEDIUM | Auto |
| 5 | Zero online presence | HIGH | Auto |
| 6 | Scam/fraud complaints in search results | CRITICAL | Keyword |
| 7 | Contact has no purchasing authority | MEDIUM | Manual |
| 8 | Inquiry focuses only on price | HIGH | Manual |
| 9 | Address appears to be virtual office | MEDIUM | Manual |
| 10 | Frequent supplier changes | MEDIUM | Manual |

### Buying Signals (Opportunity Indicators)

- **Funding** (15pts): Company raised funding recently → budget available
- **New Hire** (15pts): New VP/Director in last 90 days → vendor re-evaluation
- **Job Postings** (12pts): Hiring for roles your product addresses → gap exists
- **Competitor Usage** (8pts): Currently using competitor resin → switching opportunity
- **Trade Shows** (5pts): Exhibition participation → active, growing
- **Growth** (5pts): Headcount expansion, new offices → scaling

---

## Output Report / 报告说明

### PDF Report Sections

```
1. Header — Company, Country, Industry, Date
2. Grade Box — A/B/C score + Risk Tier
3. Risk Flags — Triggered red flags with severity
4. Buying Signals — Detected trigger events
5. Scoring Breakdown — All 9 dimensions with progress bars
6. Key Findings — Summary insights
7. Online Presence — Website, LinkedIn, Instagram URLs
8. Identity Verification — Email domain, domain age, Wayback Machine,
   official business registry
9. Payment Recommendation — Payment terms + sample policy
10. Action Recommendation — What to do next
11. Outreach Templates — Matched LinkedIn + Email messages (EN/TR)
12. Footer — Tool version & GitHub link
```

### Output Location / 输出位置

Default: `Desktop/<CompanyName>_BG_Report.pdf`

---

## Architecture / 架构

```
foreign-trade-skill-dd/
├── bg_check.py              # CLI entry (5-phase pipeline)
├── bg_core/
│   ├── __init__.py           # Package (exports all public API)
│   ├── searcher.py           # Bing multi-angle concurrent search
│   ├── scraper.py            # Website / LinkedIn / Instagram scraping
│   ├── verifier.py           # Domain WHOIS / email / Wayback / registry
│   ├── signals.py            # Buying signal detection (funding, hiring...)
│   ├── redflags.py           # 10-point red flag checker
│   ├── scorer.py             # Multi-dimensional scoring + risk tier
│   ├── reporter.py           # Bilingual PDF report generator
│   └── templates.py          # Outreach message library (6 industries)
├── requirements.txt
├── LICENSE                   # MIT
└── README.md                 # This file
```

### Pipeline / 数据流

```
Input: Company + Country
  │
  ├─[1] Search (Bing) ──→ 8 angles, ~5s concurrent
  ├─[2] Scrape ──→ Website + LinkedIn + Instagram
  ├─[3] Verify ──→ WHOIS + Email + Wayback + Registry
  ├─[4] Analyze ──→ Red Flags + Buying Signals
  └─[5] Score & Report ──→ PDF + JSON
```

---

## Use Cases / 实战案例

### Case 1: Dental Lab / 牙科实验室

```bash
python bg_check.py "VOGUE DENTAL LAB" TR -i dental \
    --email info@voguedental.com \
    --extra-founded 2023 \
    --extra-title "Owner" \
    --extra-printer yes -v
```

**Expected output:**
- Equipment: CAD/CAM, 3D Printer confirmed → +20 pts
- Industry match: dental → +10 ICP + 5 bonus
- If email is corporate: no red flag
- Result: ~70-85 pts, Grade A, Low Risk
- Template: Turkish + English dental outreach

### Case 2: BJD Artist / 娃娃艺术家

```bash
python bg_check.py "DollArt Studio" US -i bjd \
    --extra-printer yes -v --json
```

**JSON output** → pipe to CRM or automation.

### Case 3: Unknown Prospect / 未知客户

```bash
python bg_check.py "Some Company" TR -i general -v
```

**Expected:**
- No 3D printing mention → low equipment score
- No industry match → no bonus
- Unknown decision maker → low score
- Result: 30-45 pts, Grade C
- Recommendation: batch-add without note

---

## FAQ / 常见问题

**Q: Why is search returning NO for everything?**
A: Bing may rate-limit or the company may have limited English web presence. Use `--website` and `--extra-*` flags to supplement.

**Q: Can I use this for non-3D-printing prospects?**
A: Yes. Set `-i manufacturing` or `-i general`. The equipment dimension will score lower but other dimensions still work.

**Q: How accurate is the scoring?**
A: The scoring is a decision-support tool, not a replacement for human judgment. Manual hints (`--extra-*`) significantly improve accuracy.

**Q: Does it work in China without VPN?**
A: Bing search requires internet access. If Bing is blocked, use `--website` and `--extra-*` to provide data manually.

**Q: Can I batch-process a list of companies?**
A: v0.2 is single-company. Batch mode is planned for v0.3.

**Q: Is my data safe?**
A: All processing is local. No data is sent to any third-party server except public search engines (Bing).

---

## Roadmap / 路线图

- [x] v0.1 — Bing search + website scraping + basic scoring + PDF report
- [x] v0.2 — Red flags + buying signals + domain verification + risk tiering
- [ ] v0.3 — Batch mode + CRM auto-import + email finder (Hunter.io)
- [ ] v0.4 — Google search + deep LinkedIn analysis + AI-powered scoring
- [ ] v0.5 — Web UI dashboard + continuous monitoring alerts

---

## License / 许可

MIT — see [LICENSE](LICENSE).

Built for RESIONE foreign trade team / 为 RESIONE 外贸团队打造.

---

> "82% of top performers always research before outreach, vs. 49% of average performers." — LinkedIn State of Sales Report
>
> "90% of bad debt comes from new clients who were not deeply vetted." — China Export Credit Insurance Corp.
