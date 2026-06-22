"""bg_core/reporter.py v0.2 — Comprehensive bilingual PDF report.

New sections: Red Flags, Buying Signals, Risk Tier, ICP Assessment, Payment Recommendation.
"""

import os, datetime, re
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor, white
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, PageBreak
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ─── Font ───
for fp in [r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simsun.ttc',
           r'C:\Windows\Fonts\simhei.ttf']:
    if os.path.exists(fp):
        pdfmetrics.registerFont(TTFont('CJK', fp))
        break

F = 'CJK'
HEADER_BG = HexColor('#8b7355')
SUB_TITLE = HexColor('#6b5a3e')
GRID_LINE = HexColor('#e8d5c4')
ROW_WARM = HexColor('#faf7f2')
GRAY = HexColor('#999999')
GREEN = HexColor('#155724')
RED = HexColor('#721c24')
AMBER = HexColor('#856404')
GREEN_BG = HexColor('#d4edda')
RED_BG = HexColor('#f8d7da')
AMBER_BG = HexColor('#fff3cd')
FONTSZ = 9

# ─── Styles ───
def _s(name, **kw):
    d = dict(fontName=F, fontSize=FONTSZ, leading=16)
    d.update(kw)
    return ParagraphStyle(name, **d)

body = _s('body', spaceAfter=4)
small = _s('small', fontSize=8, textColor=GRAY, leading=12)
h1 = ParagraphStyle('h1', fontName=F, fontSize=18, leading=24, textColor=HEADER_BG, spaceAfter=10)
h2 = ParagraphStyle('h2', fontName=F, fontSize=13, leading=19, textColor=SUB_TITLE, spaceAfter=6, spaceBefore=14)
h3 = ParagraphStyle('h3', fontName=F, fontSize=10, leading=15, textColor=HexColor('#4a3728'), spaceAfter=4, spaceBefore=10)
tc = ParagraphStyle('tc', fontName=F, fontSize=8, leading=13)
tcb = ParagraphStyle('tcb', fontName=F, fontSize=8, leading=13)
tch = ParagraphStyle('tch', fontName=F, fontSize=8, leading=13, textColor=white)
warn = _s('warn', fontSize=8, leading=13, backColor=RED_BG, leftIndent=6)
ok_style = _s('ok', fontSize=8, leading=13, backColor=GREEN_BG, leftIndent=6)
grade_s = ParagraphStyle('gS', fontName=F, fontSize=24, leading=32, textColor=HexColor('#DAA520'))
grade_a = ParagraphStyle('gA', fontName=F, fontSize=24, leading=32, textColor=GREEN)
grade_b = ParagraphStyle('gB', fontName=F, fontSize=24, leading=32, textColor=HexColor('#0c5460'))
grade_c = ParagraphStyle('gC', fontName=F, fontSize=24, leading=32, textColor=AMBER)
grade_d = ParagraphStyle('gD', fontName=F, fontSize=24, leading=32, textColor=RED)


def _p(text, style=None):
    if style is None: style = body
    text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    return Paragraph(text, style)


def _table(data, col_widths, header=True):
    t = Table(data, colWidths=col_widths, repeatRows=1 if header else 0)
    cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('GRID', (0, 0), (-1, -1), 0.5, GRID_LINE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
    ]
    if header:
        cmds.append(('BACKGROUND', (0, 1), (-1, -1), ROW_WARM))
    t.setStyle(TableStyle(cmds))
    return t


def generate_analysis(company, country, industry, grade, score, risk_tier, insights, redflags, signals):
    """Generate comprehensive text analysis based on scoring results."""
    lines = []

    # Overall grade assessment
    grade_map = {
        'S': f'{company} 是S级超级客户 — 大型机构/品牌，决策者直达，设备完善，值得全力开发。',
        'A': f'{company} 是A级优先客户 — 有明确3D打印需求和决策链。建议定制开发信，24h内双线推进。',
        'B': f'{company} 是B级潜力客户 — 有一定信号但信息不全。用模板话术+1-2处个性化，LinkedIn先接触。',
        'C': f'{company} 是C级低优先级 — 信号有限或类型不匹配。批量加不写note，有新信号再复查。',
        'D': f'{company} 是D级跳过 — 非目标类型/网站挂了/诈骗风险。不建议投入时间。',
    }
    lines.append(grade_map.get(grade, grade_map['D']))

    # Key findings
    if insights:
        lines.append('')
        lines.append('关键发现：')
        for ins in insights[:8]:
            lines.append(f'  {ins}')

    # Risk assessment
    if redflags:
        flags_list = redflags.get('flags', [])
        if flags_list:
            lines.append('')
            lines.append(f'风险提示（{len(flags_list)}项预警）：')
            for f in flags_list:
                lines.append(f'  [{f["severity"]}] {f["label_en"]}')

    # Industry strategy tip
    tips = {
        'dental': '牙科市场建议：主推D01/D01S模型树脂（92D硬度/0.51%吸水率）+ GM01牙龈树脂（国内唯一）。强调对比欧洲品牌便宜30-50%，寄样品附参数设置指南。注意区分Dental Lab（目标客户）和Dental Clinic（非目标）。',
        'bjd': 'BJD市场建议：主推TH-BJD（全球唯一BJD专用树脂）。强调80D柔韧、不黄变、4色可选。在Instagram #bjdartist和Den of Angels论坛做口碑营销。对比ELEGOO Standard树脂脆性缺陷。',
        'designer_toys': '潮玩市场建议：主推CL-TH 9色彩色坚韧树脂（全球唯一）。强调免上色=节省30%时间，82-85D不崩边。获取Kickstarter成功项目设计师名单定向开发。寄多色样品套装展示效果。',
        'manufacturing': '制造业市场建议：主推TOUGH74 V2（34%伸长率）/ M58（22-42J/m冲击）/ K+（25.7%伸长率+0.30%低吸水）。强调ASTM全数据公开，比竞品参数透明。',
        'general': '建议先确认客户具体应用场景（牙科/BJD/工程/潮玩），再针对性推荐产品线。',
    }
    lines.append('')
    lines.append(tips.get(industry, tips['general']))

    # Payment strategy
    payment_map = {
        'S': '付款策略：可开OA/LC灵活条件。免费样品+优先寄送。',
        'A': '付款策略：OA/LC灵活条件。免费样品寄送。',
        'B': '付款策略：50%预付+50%发货前。样品对方付运费。',
        'C': '付款策略：100%前TT。样品只发付费。',
        'D': '付款策略：拒绝赊销。不发样品。',
    }
    lines.append('')
    lines.append(payment_map.get(grade, payment_map['D']))

    # Next steps
    lines.append('')
    lines.append('下一步行动：')
    if grade in ('S', 'A'):
        lines.append('  1. LinkedIn发定制note + 24h内跟邮件')
        lines.append('  2. 附产品册PDF + 样品offer')
        lines.append('  3. 记录到CRM，设7天跟进提醒')
    elif grade == 'B':
        lines.append('  1. LinkedIn发模板note（稍改1-2处）')
        lines.append('  2. 5天无回复再发邮件')
        lines.append('  3. 记录到CRM')
    elif grade == 'C':
        lines.append('  1. 批量加不写note')
        lines.append('  2. 有新信号再复查')
    else:
        lines.append('  1. 跳过，不投入时间')

    return '\n'.join(lines)


def generate_report(company, country, industry, search_data, scrape_data, score_data,
                    output_path, redflag_data=None, signal_data=None, verify_data=None):
    """Generate full v0.2 bilingual PDF report."""
    redflag_data = redflag_data or {}
    signal_data = signal_data or {}
    verify_data = verify_data or {}

    doc = SimpleDocTemplate(output_path, pagesize=A4,
                            leftMargin=16*mm, rightMargin=16*mm,
                            topMargin=16*mm, bottomMargin=16*mm,
                            title=f'BG Check: {company}',
                            author='foreign-trade-skill-dd v0.2')
    S = []
    today = datetime.date.today().strftime('%Y-%m-%d')

    # ═══ HEADER ═══
    S.append(_p(f'{company}', h1))
    S.append(_p(f'{country}  |  {industry}  |  {today}', small))
    S.append(Spacer(1, 4))
    S.append(HRFlowable(width='100%', color=GRID_LINE, thickness=1))
    S.append(Spacer(1, 8))

    # ═══ GRADE + RISK TIER ═══
    grade = score_data.get("grade", "C")
    total = score_data.get("total_score", 0)
    risk_tier = score_data.get("risk_tier", "C")
    gs_map = {"S": grade_s, "A": grade_a, "B": grade_b, "C": grade_c, "D": grade_d}
    gl_map = {"S": "S — Superior / 超级客户", "A": "A — Priority / 优先开发",
              "B": "B — Worth It / 值得开发", "C": "C — Low Priority / 低优先级",
              "D": "D — Skip / 跳过"}
    rl_map = {"A": "Low Risk / 低风险", "B": "Medium Risk / 中风险",
              "C": "High Risk / 高风险", "D": "Critical Risk / 严重风险"}
    gs = gs_map.get(grade, grade_d)
    gl = gl_map.get(grade, gl_map["D"])
    rl = rl_map.get(risk_tier, rl_map["D"])

    grade_box = Table([
        [Paragraph(f'<b>{grade}</b>', gs),
         Paragraph(f'{gl}<br/>Score: {total}/100  |  {rl}', h2)],
    ], colWidths=[28*mm, 132*mm])
    grade_box.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LEFTPADDING', (1, 0), (1, 0), 10)]))
    S.append(grade_box)
    S.append(Spacer(1, 8))

    # ═══ RISK FLAGS (NEW) ═══
    flags = redflag_data.get("flags", [])
    if flags:
        S.append(_p('Risk Flags / 风险预警', h3))
        for f in flags:
            icon = {'critical': 'CRIT', 'high': 'HIGH', 'medium': 'MED'}.get(f.get('severity', ''), '')
            style = warn if f['severity'] in ('critical', 'high') else ok_style
            S.append(_p(f'[{icon}] {f.get("label_en", "")} / {f.get("label_cn", "")}', style))
        S.append(Spacer(1, 4))

    # ═══ BUYING SIGNALS (NEW) ═══
    sig_score = signal_data.get("total_signal_score", 0)
    if sig_score > 0:
        S.append(_p(f'Buying Signals / 购买信号 (+{sig_score})', h3))
        for cat in ["funding_signals", "hiring_signals", "job_postings_signals",
                     "competitor_usage_signals", "trade_shows_signals", "growth_signals"]:
            items = signal_data.get(cat, [])
            if items:
                for item in items[:2]:
                    S.append(_p(f'  [{cat.replace("_signals","").replace("_"," ").title()}] {item["text"]}', small))
        S.append(Spacer(1, 4))

    # ═══ DIMENSION SCORES ═══
    S.append(_p('Scoring Breakdown / 评分明细', h3))
    dims = score_data.get("dimension_scores", {})
    dim_data = [['Dimension / 维度', 'Score', 'Progress']]
    for key, d in dims.items():
        sc = d.get("score", 0)
        mx = d.get("max", 5)
        label = d.get("label", key)
        bar = '█' * abs(sc) + '░' * max(0, mx - abs(sc))
        if sc < 0:
            bar = f'({sc}) ' + bar
        dim_data.append([Paragraph(label, tc), Paragraph(f'{sc}/{mx}', tcb), Paragraph(bar, tc)])

    col_w = [72*mm, 16*mm, 72*mm]
    dim_table = Table(dim_data, colWidths=col_w, repeatRows=1)
    dim_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('BACKGROUND', (0, 1), (-1, -1), ROW_WARM),
        ('GRID', (0, 0), (-1, -1), 0.5, GRID_LINE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
    ]))
    S.append(dim_table)
    S.append(Spacer(1, 8))

    # ═══ KEY FINDINGS ═══
    insights = score_data.get("insights", [])
    if insights:
        S.append(_p('Key Findings / 关键发现', h3))
        for ins in insights:
            S.append(_p(f'  {ins}', body))
        S.append(Spacer(1, 4))

    # ═══ ONLINE PRESENCE ═══
    S.append(_p('Online Presence / 线上存在', h3))
    ssum = search_data.get("summary", {})
    items = []
    if ssum.get("found_website"):
        for u in ssum.get("possible_website_urls", [])[:2]:
            items.append(f'Website: {u}')
    else:
        items.append('Website: Not found')
    if ssum.get("found_linkedin"):
        for u in ssum.get("possible_linkedin_urls", [])[:1]:
            items.append(f'LinkedIn: {u}')
    if ssum.get("found_instagram"):
        for u in ssum.get("possible_instagram_urls", [])[:1]:
            items.append(f'Instagram: {u}')
    for it in items:
        S.append(_p(f'  {it}', body))

    # Website info
    wd = scrape_data.get("website", {})
    if wd and not wd.get("error") and wd.get("about_text"):
        S.append(_p(f'About: {wd["about_text"][:400]}', small))
    equip = wd.get("equipment_mentions", [])
    if equip:
        S.append(_p(f'Equipment: {", ".join(equip)}', body))
    svc = wd.get("services", [])
    if svc:
        S.append(_p(f'Services: {", ".join(svc)}', body))
    S.append(Spacer(1, 6))

    # ═══ VERIFICATION (NEW) ═══
    if verify_data:
        S.append(_p('Verification / 身份核实', h3))
        ec = verify_data.get("email_check", {})
        if ec:
            S.append(_p(f'Email: {ec.get("domain", "N/A")} ({"Corporate" if ec.get("is_corporate") else "Free — CAUTION"})', body))
        dc = verify_data.get("domain_check", {})
        if dc:
            age = dc.get("age_years", "?")
            S.append(_p(f'Domain Age: {age} years (Registered: {dc.get("registered", "?")})', body))
        wb = verify_data.get("wayback_check", {})
        if wb and wb.get("has_history"):
            S.append(_p(f'Wayback Machine: Since {wb.get("first_snapshot", "?")} ({wb.get("years_tracked", 0)}yr history)', body))
        reg = verify_data.get("registry")
        if reg:
            S.append(_p(f'Official Registry: {reg["name"]} — {reg["url"]}', small))
        S.append(Spacer(1, 6))

    # ═══ PAYMENT RECOMMENDATION (NEW) ═══
    S.append(_p('Payment & Sample Policy / 付款与样品建议', h3))
    pmt = score_data.get("payment_recommendation", {})
    S.append(_p(f'Payment: {pmt.get("en", "")} / {pmt.get("cn", "")}', body))
    S.append(_p(f'Sample: {score_data.get("sample_policy", "")}', body))
    S.append(Spacer(1, 6))

    # ═══ RECOMMENDATION ═══
    S.append(_p('Recommendation / 行动建议', h3))
    S.append(_p(score_data.get("recommendation", ""), body))
    S.append(Spacer(1, 8))

    # ═══ ANALYSIS & RECOMMENDATIONS (NEW) ═══
    S.append(_p('Analysis & Recommendations / 分析建议', h2))
    analysis_text = generate_analysis(company, country, industry, grade, score_data.get('total_score', 0),
                                     risk_tier, score_data.get('insights', []), redflag_data, signal_data)
    for line in analysis_text.split('\n'):
        if line.startswith('  ') and not line.startswith('   '):
            S.append(_p(line.strip(), body))
        elif line.startswith('   '):
            S.append(_p(line.strip(), small))
        elif line.strip():
            S.append(_p(line.strip(), body if not line.startswith('关键') and not line.startswith('风险') and not line.startswith('下一步') else h3))
        else:
            S.append(Spacer(1, 4))
    S.append(Spacer(1, 10))

    # ═══ OUTREACH TEMPLATES ═══
    from .templates import get_all_templates_for_profile
    templates = get_all_templates_for_profile(industry, country, grade)
    if templates:
        S.append(_p('Recommended Outreach / 推荐话术', h3))
        for channel, langs in templates.items():
            for lang, text in langs.items():
                ch_label = "LinkedIn" if channel == "linkedin" else "Email"
                S.append(_p(f'[{ch_label} / {lang.upper()}]', small))
                preview = text[:350] + ('...' if len(text) > 350 else '')
                S.append(_p(preview, _s('tpl', fontSize=8, leading=12, leftIndent=8)))
                S.append(Spacer(1, 3))

    # ═══ FOOTER ═══
    S.append(Spacer(1, 6))
    S.append(HRFlowable(width='100%', color=GRID_LINE, thickness=1))
    S.append(_p('Generated by foreign-trade-skill-dd v0.2 — github.com/1948128510jj-hue/foreign-trade-skill-dd', small))

    doc.build(S)
    return output_path
