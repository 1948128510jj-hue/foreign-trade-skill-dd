"""bg_core/templates.py — Outreach message templates matched to prospect profile.

Templates are keyed by (industry, market, language, grade).
Returns the best-matching template based on prospect findings.
"""

TEMPLATES = {
    # ─── Dental ───
    ("dental", "turkey", "linkedin", "A"): {
        "en": (
            "Hi, I'm with RESIONE — we make D01S dental model resin (92D, matte stone finish, "
            "0.51% water absorption). Noticed your lab in Istanbul uses 3D printing for dental "
            "prosthetics. Would love to connect and share specs."
        ),
        "tr": (
            "Merhaba, RESIONE'da dental 3D baski recineleri uretiyoruz. D01S model recinemiz "
            "(92D, mat tas yuzey) protez modelleri icin ideal. Laboratuvarinizin dijital dis "
            "hekimligindeki calismalarini gordum. Baglanti kurmak isterim."
        ),
    },
    ("dental", "turkey", "email", "A"): {
        "en": (
            "Subject: RESIONE D01S — High-Precision Model Resin for Your 3D Printing Workflow\n\n"
            "Merhaba [Name],\n\n"
            "I'm with RESIONE, a 3D printing resin manufacturer in Shenzhen. Your lab's use of "
            "CAD/CAM and 3D printing for dental prosthetics caught my attention.\n\n"
            "Our D01S dental model resin:\n"
            "- 92D Shore hardness\n"
            "- 0.51% water absorption — dimensionally stable\n"
            "- Matte stone-like surface — no post-spray needed\n"
            "- Compatible with all LCD/DLP printers\n\n"
            "I'd be happy to send a sample bottle to Istanbul for you to test. "
            "Delivery typically takes 7-10 days.\n\n"
            "Would a sample be useful for your workflow?\n\n"
            "Best regards,\n[Signature]"
        ),
    },
    ("dental", "usa", "linkedin", "A"): {
        "en": (
            "Hi, I'm with RESIONE — we make D01S dental model resin (92D, matte stone finish). "
            "Noticed your lab's work in digital dentistry. Would love to connect and share our "
            "dental line specs if relevant."
        ),
    },
    ("dental", "usa", "email", "A"): {
        "en": (
            "Subject: RESIONE D01S — High-Precision Dental Model Resin (Sample Available)\n\n"
            "Hi [Name],\n\n"
            "I'm with RESIONE (Shenzhen) — we manufacture dental 3D printing resins. "
            "Noticed your lab's work and thought our D01S might be relevant.\n\n"
            "D01S specs: 92D Shore, 0.51% water absorption, matte stone finish, "
            "compatible with all major LCD/DLP printers.\n\n"
            "I'd love to send you a sample bottle to test — no cost, no commitment.\n\n"
            "Would a sample be helpful?\n\n"
            "Best,\n[Signature]"
        ),
    },

    # ─── BJD ───
    ("bjd", "turkey", "linkedin", "A"): {
        "en": (
            "Hi, RESIONE makes TH-BJD resin specifically for ball-jointed dolls — 80D, "
            "non-yellowing, available in cream white/pink/bronze. Your BJD work is beautiful. "
            "Would love to connect."
        ),
        "tr": (
            "Merhaba, RESIONE'da BJD bebekler icin ozel TH-BJD recinesi uretiyoruz. "
            "Bebek calismalariniz cok guzel! Tanismak ve detay paylasmak isterim."
        ),
    },
    ("bjd", "usa", "linkedin", "A"): {
        "en": (
            "Hi, RESIONE makes TH-BJD resin formulated for ball-jointed dolls — 80D hardness, "
            "non-yellowing, 4 colors. Love your BJD creations. Would be great to connect."
        ),
    },

    # ─── CL / Designer Toys ───
    ("designer_toys", "turkey", "linkedin", "A"): {
        "en": (
            "Hi, RESIONE makes CL-TH colored tough resin — 9 colors, 82-85D, built for "
            "designer toys and mecha models. Love your designs. Let's connect — happy to "
            "share samples."
        ),
    },
    ("designer_toys", "usa", "linkedin", "A"): {
        "en": (
            "Hi, RESIONE makes CL-TH colored tough resin — 9 colors, chip-resistant, "
            "82-85D. Your designer toys are awesome! Would love to connect."
        ),
    },

    # ─── Generic / Distributor ───
    ("manufacturing", "general", "email", "A"): {
        "en": (
            "Subject: RESIONE — 3D Printing Resin Manufacturer (Distribution Partnership?)\n\n"
            "Hi [Name],\n\n"
            "RESIONE is a 3D printing resin manufacturer in Shenzhen with 35+ formulations "
            "covering dental, engineering, and hobby markets.\n\n"
            "We're looking for distribution partners and noticed your presence in the "
            "3D printing space.\n\n"
            "Would you be open to a conversation about partnership?\n\n"
            "Best,\n[Signature]"
        ),
    },

    # ─── B-tier fallbacks (shorter, more casual) ───
    ("dental", "general", "linkedin", "B"): {
        "en": (
            "Hi, I'm in dental resin manufacturing at RESIONE. Impressed by your work in "
            "digital dentistry. Let's connect!"
        ),
    },
    ("bjd", "general", "linkedin", "B"): {
        "en": (
            "Hi, love your doll work! I make BJD-specific 3D printing resin at RESIONE. "
            "Would love to connect with fellow creators."
        ),
    },
    ("designer_toys", "general", "linkedin", "B"): {
        "en": (
            "Hi, your designer toys are awesome! I make colored tough resin for collectible "
            "figures at RESIONE. Let's connect."
        ),
    },
}


def get_template(industry, country, channel="linkedin", grade="B", language="en"):
    """Get best matching outreach template.

    Args:
        industry: dental / bjd / designer_toys / manufacturing / general
        country: turkey / usa / general
        channel: linkedin / email
        grade: A / B / C
        language: en / tr

    Returns:
        str: template text, or None if no match
    """
    # Try exact match
    for (ind, cty, ch, gr), texts in TEMPLATES.items():
        if ind == industry and cty == country and ch == channel and gr == grade:
            return texts.get(language, texts.get("en"))

    # Fall back: same industry, general country
    for (ind, cty, ch, gr), texts in TEMPLATES.items():
        if ind == industry and cty == "general" and ch == channel and gr == grade:
            return texts.get(language, texts.get("en"))

    # Fall back: same industry, B grade
    for (ind, cty, ch, gr), texts in TEMPLATES.items():
        if ind == industry and cty == "general" and ch == channel and gr == "B":
            return texts.get(language, texts.get("en"))

    return None


def get_all_templates_for_profile(industry, country, grade="A"):
    """Get all relevant templates (LinkedIn + Email, EN + TR) for a prospect."""
    results = {}
    for channel in ["linkedin", "email"]:
        results[channel] = {}
        for lang in ["en", "tr"]:
            tpl = get_template(industry, country, channel, grade, lang)
            if tpl:
                results[channel][lang] = tpl
    return results
