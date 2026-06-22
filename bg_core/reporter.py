"""bg_core/reporter.py — Bilingual PDF report generation for prospect background checks.

Uses reportlab with CJK font support (same proven single-font pattern).
"""

import os
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.colors import HexColor, white
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

import re

# ─── Font (proven single-font pattern) ───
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
GRAY_TEXT = HexColor('#999999')
GREEN = HexColor('#155724')
RED = HexColor('#721c24')
YELLOW_BG = HexColor('#fff3cd')
GREEN_BG = HexColor('#d4edda')
RED_BG = HexColor('#f8d7da')

FONTSZ = 9


def _style(name, **kw):
    defaults = dict(fontName=F, fontSize=FONTSZ, leading=16)
    defaults.update(kw)
    return ParagraphStyle(name, **defaults)


def _p(text, style=None):
    if style is None:
        style = body_style
    # Escape XML special chars (but not <b> tags we're about to add)
    text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    # Bold: **text** → <b>text</b>
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    return Paragraph(text, style)


body_style = _style('body', spaceAfter=4)
title_style = ParagraphStyle('title', fontName=F, fontSize=18, leading=24,
                             textColor=HEADER_BG, spaceAfter=10)
h2_style = ParagraphStyle('h2', fontName=F, fontSize=13, leading=19,
                          textColor=SUB_TITLE, spaceAfter=6, spaceBefore=14)
h3_style = ParagraphStyle('h3', fontName=F, fontSize=10, leading=15,
                          textColor=HexColor('#4a3728'), spaceAfter=4, spaceBefore=10)
grade_a = ParagraphStyle('gradeA', fontName=F, fontSize=22, leading=30, textColor=GREEN)
grade_b = ParagraphStyle('gradeB', fontName=F, fontSize=22, leading=30, textColor=HexColor('#856404'))
grade_c = ParagraphStyle('gradeC', fontName=F, fontSize=22, leading=30, textColor=HexColor('#721c24'))
small_style = _style('small', fontSize=8, textColor=GRAY_TEXT, leading=12)
tcell = ParagraphStyle('tcell', fontName=F, fontSize=8, leading=13)
tcell_b = ParagraphStyle('tcell_b', fontName=F, fontSize=8, leading=13)
tcell_h = ParagraphStyle('tcell_h', fontName=F, fontSize=8, leading=13, textColor=white)


def generate_report(company_name, country, industry, search_data, scrape_data, score_data, output_path):
    """Generate a bilingual PDF background check report.

    Args:
        company_name: str
        country: str
        industry: str (dental/bjd/designer_toys/manufacturing)
        search_data: dict from ProspectSearcher.run_all()
        scrape_data: dict from website/LinkedIn/Instagram scrapers
        score_data: dict from ProspectScorer.evaluate()
        output_path: str — path to save PDF
    """
    doc = SimpleDocTemplate(output_path, pagesize=A4,
                            leftMargin=16*mm, rightMargin=16*mm,
                            topMargin=18*mm, bottomMargin=18*mm,
                            title=f'Background Check: {company_name}',
                            author='RESIONE foreign-trade-skill-dd')
    story = []

    today = datetime.date.today().strftime('%Y-%m-%d')

    # ─── Header ───
    story.append(_p(f'{company_name}', title_style))
    story.append(_p(
        f'{country}  |  {industry}  |  Report Date / 报告日期: {today}',
        small_style
    ))
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width='100%', color=GRID_LINE, thickness=1))
    story.append(Spacer(1, 10))

    # ─── Grade Box ───
    grade = score_data.get("grade", "C")
    total = score_data.get("total_score", 0)
    grade_style = {"A": grade_a, "B": grade_b, "C": grade_c}[grade]
    grade_label = {"A": "A — High Priority / 高优先级", "B": "B — Worth It / 值得开发", "C": "C — Low Priority / 低优先级"}[grade]

    grade_table = Table([
        [Paragraph(f'<b>{grade}</b>', grade_style),
         Paragraph(f'{grade_label}<br/>Score: {total}/100', h2_style)],
    ], colWidths=[30*mm, 130*mm])
    grade_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (1, 0), (1, 0), 10),
    ]))
    story.append(grade_table)
    story.append(Spacer(1, 8))

    # ─── Dimension Scores ───
    story.append(_p('Scoring Breakdown / 评分明细', h3_style))
    dims = score_data.get("dimension_scores", {})
    dim_data = [['Dimension / 维度', 'Score / 得分', 'Bar / 进度']]
    for key, d in dims.items():
        label = d.get("label", key)
        sc = d.get("score", 0)
        mx = d.get("max", 5)
        bar = '█' * sc + '░' * (mx - sc)
        dim_data.append([
            Paragraph(label, tcell),
            Paragraph(f'{sc}/{mx}', tcell_b),
            Paragraph(bar, tcell),
        ])
    dim_table = Table(dim_data, colWidths=[70*mm, 20*mm, 70*mm])
    dim_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('BACKGROUND', (0, 1), (-1, -1), ROW_WARM),
        ('GRID', (0, 0), (-1, -1), 0.5, GRID_LINE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(dim_table)
    story.append(Spacer(1, 10))

    # ─── Key Findings ───
    story.append(_p('Key Findings / 关键发现', h3_style))
    insights = score_data.get("insights", [])
    if insights:
        for ins in insights:
            story.append(_p(f'• {ins}', body_style))
    else:
        story.append(_p('(No significant signals detected / 未发现显著信号)', small_style))
    story.append(Spacer(1, 10))

    # ─── Search Results Summary ───
    story.append(_p('Online Presence / 线上存在', h3_style))
    summary = search_data.get("summary", {})
    presence_items = []
    if summary.get("found_website"):
        urls = summary.get("possible_website_urls", [])
        for u in urls[:3]:
            presence_items.append(f'• Website / 官网: {u}')
    else:
        presence_items.append('• Website: Not found / 未找到')
    if summary.get("found_linkedin"):
        urls = summary.get("possible_linkedin_urls", [])
        for u in urls[:2]:
            presence_items.append(f'• LinkedIn: {u}')
    if summary.get("found_instagram"):
        urls = summary.get("possible_instagram_urls", [])
        for u in urls[:2]:
            presence_items.append(f'• Instagram: {u}')
    if summary.get("found_facebook"):
        presence_items.append('• Facebook: Found / 已找到')

    for item in presence_items:
        story.append(_p(item, body_style))
    story.append(Spacer(1, 8))

    # ─── Scraped Info ───
    website_data = scrape_data.get("website", {})
    if website_data and not website_data.get("error"):
        story.append(_p('Company Website Info / 官网信息', h3_style))
        if website_data.get("about_text"):
            story.append(_p(f'About: {website_data["about_text"][:500]}', _style('about', fontSize=8, leading=13)))
        equip = website_data.get("equipment_mentions", [])
        if equip:
            story.append(_p(f'Equipment / 设备: {", ".join(equip)}', body_style))
        svc = website_data.get("services", [])
        if svc:
            story.append(_p(f'Services / 服务: {", ".join(svc)}', body_style))

    ig_data = scrape_data.get("instagram", {})
    if ig_data.get("found"):
        story.append(_p('Instagram Info / Instagram 信息', h3_style))
        story.append(_p(
            f'@{ig_data.get("username", "")}  |  '
            f'Posts: {ig_data.get("post_count", "?")}  |  '
            f'Followers: {ig_data.get("follower_count", "?")}',
            body_style
        ))
        if ig_data.get("bio"):
            story.append(_p(f'Bio: {ig_data["bio"]}', body_style))
    story.append(Spacer(1, 10))

    # ─── Recommendation ───
    story.append(_p('Recommendation / 建议', h3_style))
    story.append(_p(score_data.get("recommendation", "Insufficient data / 数据不足"), body_style))
    story.append(Spacer(1, 10))

    # ─── Recommended Template ───
    story.append(_p('Recommended Outreach Template / 推荐话术', h3_style))
    from .templates import get_all_templates_for_profile
    templates = get_all_templates_for_profile(industry, country, grade)
    for channel, langs in templates.items():
        for lang, text in langs.items():
            ch_label = "LinkedIn" if channel == "linkedin" else "Email"
            lg_label = "EN" if lang == "en" else "TR"
            story.append(_p(f'[{ch_label} / {lg_label}]', _style('label', fontSize=8, textColor=GRAY_TEXT)))
            # Truncate template for report display
            preview = text[:400] + ('...' if len(text) > 400 else '')
            story.append(_p(preview, _style('tpl', fontSize=8, leading=12, leftIndent=8)))
            story.append(Spacer(1, 4))
    story.append(Spacer(1, 8))

    # ─── Footer ───
    story.append(HRFlowable(width='100%', color=GRID_LINE, thickness=1))
    story.append(Spacer(1, 4))
    story.append(_p(
        'Generated by foreign-trade-skill-dd — RESIONE Prospect Research Tool / 外贸背调工具',
        small_style
    ))

    doc.build(story)
    return output_path
