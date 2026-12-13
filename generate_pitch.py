"""
generate_pitch.py – Generates a 3-slide pitch PDF for Annapoorna Tiffin Centre.

Requirements:  pip install reportlab
Run with:      python generate_pitch.py
Output:        pitch.pdf  (in the project root)
"""

import sys

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
except ImportError:
    print(
        "\n[ERROR] reportlab is not installed.\n"
        "Install it with:  pip install reportlab\n"
        "Then re-run:       python generate_pitch.py\n"
    )
    sys.exit(1)


# ── Colour palette (matches CSS design system) ─────────────────────────────
C_GREEN_DARK   = colors.HexColor("#15803D")
C_GREEN_MID    = colors.HexColor("#22C55E")
C_GREEN_LIGHT  = colors.HexColor("#DCFCE7")
C_GREEN_XLIGHT = colors.HexColor("#F0FDF4")
C_SLATE_900    = colors.HexColor("#0F172A")
C_SLATE_700    = colors.HexColor("#334155")
C_SLATE_500    = colors.HexColor("#475569")
C_SLATE_200    = colors.HexColor("#E2E8F0")
C_SLATE_50     = colors.HexColor("#F8FAFC")
C_WHITE        = colors.white
C_ROSE_TEXT    = colors.HexColor("#BE123C")
C_ROSE_BG      = colors.HexColor("#FFF1F2")
C_AMBER_TEXT   = colors.HexColor("#92400E")
C_AMBER_BG     = colors.HexColor("#FFFBEB")

PAGE_W, PAGE_H = A4
MARGIN = 1.8 * cm

# ── Styles ─────────────────────────────────────────────────────────────────
base_styles = getSampleStyleSheet()

def make_styles():
    s = {}

    s["slide_number"] = ParagraphStyle(
        "slide_number",
        fontName="Helvetica",
        fontSize=9,
        textColor=C_SLATE_500,
        alignment=TA_RIGHT,
    )
    s["tag"] = ParagraphStyle(
        "tag",
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=C_GREEN_DARK,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    s["h1"] = ParagraphStyle(
        "h1",
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=C_SLATE_900,
        leading=28,
        spaceAfter=8,
    )
    s["h2"] = ParagraphStyle(
        "h2",
        fontName="Helvetica-Bold",
        fontSize=16,
        textColor=C_SLATE_900,
        leading=22,
        spaceAfter=6,
    )
    s["body"] = ParagraphStyle(
        "body",
        fontName="Helvetica",
        fontSize=11,
        textColor=C_SLATE_700,
        leading=17,
        spaceAfter=6,
    )
    s["body_sm"] = ParagraphStyle(
        "body_sm",
        fontName="Helvetica",
        fontSize=9.5,
        textColor=C_SLATE_500,
        leading=14,
        spaceAfter=4,
    )
    s["stat_big"] = ParagraphStyle(
        "stat_big",
        fontName="Helvetica-Bold",
        fontSize=28,
        textColor=C_GREEN_DARK,
        leading=32,
        alignment=TA_CENTER,
    )
    s["stat_label"] = ParagraphStyle(
        "stat_label",
        fontName="Helvetica",
        fontSize=9,
        textColor=C_SLATE_500,
        alignment=TA_CENTER,
        leading=13,
    )
    s["table_header"] = ParagraphStyle(
        "table_header",
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=C_WHITE,
    )
    s["table_cell"] = ParagraphStyle(
        "table_cell",
        fontName="Helvetica",
        fontSize=9,
        textColor=C_SLATE_700,
        leading=13,
    )
    s["cell_green"] = ParagraphStyle(
        "cell_green",
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=C_GREEN_DARK,
    )
    s["cell_rose"] = ParagraphStyle(
        "cell_rose",
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=C_ROSE_TEXT,
    )
    s["footer"] = ParagraphStyle(
        "footer",
        fontName="Helvetica",
        fontSize=8,
        textColor=C_SLATE_500,
        alignment=TA_CENTER,
    )
    s["highlight_box"] = ParagraphStyle(
        "highlight_box",
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=C_GREEN_DARK,
        leading=18,
        backColor=C_GREEN_XLIGHT,
        borderPad=8,
    )
    return s


# ── Slide builder ───────────────────────────────────────────────────────────

def divider(color=C_SLATE_200, thickness=0.5):
    return HRFlowable(
        width="100%", thickness=thickness, color=color,
        spaceAfter=10, spaceBefore=4,
    )


def build_story(st):
    story = []

    # ═══════════════════════════════════════════════════════════════════
    # SLIDE 1 – The Client Problem
    # ═══════════════════════════════════════════════════════════════════
    story.append(Paragraph("SLIDE 1 OF 3", st["slide_number"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("THE CLIENT PROBLEM", st["tag"]))
    story.append(Paragraph(
        "Annapoorna Tiffin Centre, Mysuru –<br/>Manual Lunch Order Chaos",
        st["h1"],
    ))
    story.append(divider())

    story.append(Paragraph(
        "Annapoorna Tiffin Centre serves dozens of offices across Mysuru every weekday. "
        "Before this system, orders arrived by phone and WhatsApp — with no cutoff enforcement, "
        "no central ledger, and no way to separate Kitchen 1 from Kitchen 2 demand.",
        st["body"],
    ))
    story.append(Spacer(1, 0.3 * cm))

    # Pain points table
    pain_data = [
        [Paragraph("Pain Point",    st["table_header"]),
         Paragraph("Impact",        st["table_header"])],
        [Paragraph("No hard cutoff → late orders accepted",          st["table_cell"]),
         Paragraph("Kitchen overruns, wasted stock",                  st["table_cell"])],
        [Paragraph("Phone/WhatsApp ledger → miscounts",              st["table_cell"]),
         Paragraph("15 boxes/month wasted on average",               st["table_cell"])],
        [Paragraph("Kitchen 1 vs 2 confusion",                       st["table_cell"]),
         Paragraph("Mis-routed deliveries, unhappy clients",         st["table_cell"])],
        [Paragraph("Manual tallying every morning",                  st["table_cell"]),
         Paragraph("15 hrs/month of avoidable staff effort",         st["table_cell"])],
        [Paragraph("No audit trail for disputes",                    st["table_cell"]),
         Paragraph("Client trust erosion over time",                 st["table_cell"])],
    ]
    pain_table = Table(pain_data, colWidths=[(PAGE_W - 2 * MARGIN) * 0.52,
                                              (PAGE_W - 2 * MARGIN) * 0.48])
    pain_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  C_GREEN_DARK),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  C_WHITE),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0),  9),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [C_WHITE, C_SLATE_50]),
        ("GRID",          (0, 0), (-1, -1), 0.4, C_SLATE_200),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(pain_table)
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph(
        "Cost of the status quo:  1.5 error-days × 15 wasted boxes × ₹80/box "
        "= <b>₹1,800/month → ₹21,600/year</b>, plus 15 hrs/month of manual effort.",
        st["body"],
    ))

    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph(
        "Annapoorna Tiffin Centre • Mysuru  |  Smart Lunch Order Management System",
        st["footer"],
    ))

    # ── Page break ──────────────────────────────────────────────────────
    from reportlab.platypus import PageBreak
    story.append(PageBreak())


    # ═══════════════════════════════════════════════════════════════════
    # SLIDE 2 – Live Solution & 10 AM Cutoff + Kitchen Totals
    # ═══════════════════════════════════════════════════════════════════
    story.append(Paragraph("SLIDE 2 OF 3", st["slide_number"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("THE LIVE SOLUTION", st["tag"]))
    story.append(Paragraph(
        "Automated 10:00 AM Cutoff & Real-Time Kitchen Dashboard",
        st["h1"],
    ))
    story.append(divider())

    story.append(Paragraph(
        "The <b>Annapoorna Tiffin Centre Smart Lunch Order Management System</b> replaces "
        "ad-hoc WhatsApp orders with a minimal web portal accessible from any browser. "
        "A single business rule governs every submission:",
        st["body"],
    ))
    story.append(Spacer(1, 0.2 * cm))

    # Rule callout
    rule_data = [[
        Paragraph(
            "⏰  Orders submitted <b>before 10:00 AM IST</b> → ACCEPTED<br/>"
            "⛔  Orders submitted <b>at or after 10:00 AM IST</b> → REJECTED automatically",
            ParagraphStyle(
                "rule", fontName="Helvetica-Bold", fontSize=11,
                textColor=C_GREEN_DARK, leading=20,
            )
        )
    ]]
    rule_table = Table(rule_data, colWidths=[PAGE_W - 2 * MARGIN])
    rule_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C_GREEN_XLIGHT),
        ("BOX",           (0, 0), (-1, -1), 1, C_GREEN_MID),
        ("TOPPADDING",    (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING",   (0, 0), (-1, -1), 14),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
    ]))
    story.append(rule_table)
    story.append(Spacer(1, 0.4 * cm))

    # Sample orders table
    story.append(Paragraph("Sample Orders – Today's Ledger", st["h2"]))
    orders_data = [
        [Paragraph(h, st["table_header"]) for h in
         ["Office", "Kitchen", "Veg", "Non-Veg", "Time (IST)", "Status"]],
        ["Hebbal Software Office",      "Kitchen 1", "40", "20", "09:12 AM",
         Paragraph("✓ Accepted",   st["cell_green"])],
        ["Saraswathipuram Bank Branch", "Kitchen 1", "15",  "0", "09:58 AM",
         Paragraph("✓ Accepted",   st["cell_green"])],
        ["Law College Office",          "Kitchen 2",  "0", "10", "10:04 AM",
         Paragraph("✗ Rejected",   st["cell_rose"])],
        ["Hospital Admin",              "Kitchen 2", "30",  "0", "08:40 AM",
         Paragraph("✓ Accepted",   st["cell_green"])],
    ]
    col_w = (PAGE_W - 2 * MARGIN)
    orders_table = Table(
        orders_data,
        colWidths=[col_w*0.30, col_w*0.13, col_w*0.08,
                   col_w*0.10, col_w*0.17, col_w*0.22],
    )
    orders_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  C_SLATE_900),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  C_WHITE),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [C_WHITE, C_SLATE_50]),
        ("BACKGROUND",    (0, 3), (-1, 3),  C_ROSE_BG),
        ("GRID",          (0, 0), (-1, -1), 0.4, C_SLATE_200),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 1), (-1, -1), 9),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(orders_table)
    story.append(Spacer(1, 0.4 * cm))

    # Kitchen totals
    story.append(Paragraph("Kitchen Totals (Accepted Orders Only)", st["h2"]))
    kt_data = [
        [Paragraph(h, st["table_header"]) for h in
         ["Kitchen", "Veg Boxes", "Non-Veg Boxes", "Total Boxes"]],
        ["Kitchen 1", "55", "20", "75"],
        ["Kitchen 2", "30",  "0", "30"],
        [Paragraph("<b>Grand Total</b>", ParagraphStyle("bold9", fontName="Helvetica-Bold", fontSize=9, textColor=C_SLATE_900)),
         Paragraph("<b>85</b>",   ParagraphStyle("bold9g", fontName="Helvetica-Bold", fontSize=9, textColor=C_GREEN_DARK)),
         Paragraph("<b>20</b>",   ParagraphStyle("bold9g", fontName="Helvetica-Bold", fontSize=9, textColor=C_GREEN_DARK)),
         Paragraph("<b>105</b>",  ParagraphStyle("bold9g", fontName="Helvetica-Bold", fontSize=9, textColor=C_GREEN_DARK))],
    ]
    kt_table = Table(kt_data, colWidths=[col_w*0.28, col_w*0.24, col_w*0.24, col_w*0.24])
    kt_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  C_GREEN_DARK),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  C_WHITE),
        ("ROWBACKGROUNDS",(0, 1), (3, 2),   [C_WHITE, C_GREEN_XLIGHT]),
        ("BACKGROUND",    (0, 3), (-1, 3),  C_GREEN_LIGHT),
        ("GRID",          (0, 0), (-1, -1), 0.4, C_SLATE_200),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("FONTNAME",      (0, 1), (0, 2),   "Helvetica"),
        ("FONTSIZE",      (0, 1), (-1, -1), 9),
        ("ALIGN",         (1, 0), (-1, -1), "CENTER"),
    ]))
    story.append(kt_table)

    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph(
        "Annapoorna Tiffin Centre • Mysuru  |  Smart Lunch Order Management System",
        st["footer"],
    ))
    story.append(PageBreak())


    # ═══════════════════════════════════════════════════════════════════
    # SLIDE 3 – Business Value & CI/CD Reliability
    # ═══════════════════════════════════════════════════════════════════
    story.append(Paragraph("SLIDE 3 OF 3", st["slide_number"]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("BUSINESS VALUE & RELIABILITY", st["tag"]))
    story.append(Paragraph(
        "Numbers That Matter + CI/CD-Backed Confidence",
        st["h1"],
    ))
    story.append(divider())

    # Stat cards row
    stat_items = [
        ("₹21,600", "Annual savings\nfrom eliminating order errors"),
        ("15 hrs",  "Staff time saved\nper month"),
        ("100%",    "Automated cutoff\nenforcement – zero exceptions"),
        ("2",       "Kitchens tracked\nindependently in real time"),
    ]
    stat_cells = []
    for val, label in stat_items:
        cell = [
            Paragraph(val,   st["stat_big"]),
            Spacer(1, 0.1 * cm),
            Paragraph(label, st["stat_label"]),
        ]
        stat_cells.append(cell)

    # Render as 2×2 grid of Table cells
    stat_data = [stat_cells[:2], stat_cells[2:]]
    half = (PAGE_W - 2 * MARGIN) / 2 - 0.2 * cm
    stat_table = Table(stat_data, colWidths=[half, half], rowHeights=[3.5*cm, 3.5*cm])
    stat_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C_GREEN_XLIGHT),
        ("BOX",           (0, 0), (-1, -1), 0.5, C_SLATE_200),
        ("INNERGRID",     (0, 0), (-1, -1), 0.5, C_SLATE_200),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",         (0, 0), (-1, -1), "CENTRE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(stat_table)
    story.append(Spacer(1, 0.5 * cm))

    # CI/CD section
    story.append(Paragraph("CI/CD Reliability Pipeline", st["h2"]))
    story.append(Paragraph(
        "Every code push triggers a <b>GitHub Actions</b> workflow that installs dependencies "
        "and runs the full <b>pytest</b> suite (Python 3.11 + 3.12). "
        "The pipeline verifies all six categories of business logic:",
        st["body"],
    ))
    story.append(Spacer(1, 0.2 * cm))

    ci_items = [
        ("1", "Pre-cutoff orders (09:58 AM) are accepted"),
        ("2", "Exact-cutoff orders (10:00 AM) are rejected"),
        ("3", "Post-cutoff orders (10:04 AM) are rejected"),
        ("4", "Kitchen-wise totals calculate accurately"),
        ("5", "Rejected orders excluded from all totals"),
        ("6", "Invalid inputs (empty name, negatives, zero qty) blocked"),
    ]
    ci_data = [[
        Paragraph(f"#{n}", ParagraphStyle("num", fontName="Helvetica-Bold", fontSize=9, textColor=C_GREEN_DARK)),
        Paragraph(label,   st["table_cell"]),
    ] for n, label in ci_items]
    ci_table = Table(ci_data, colWidths=[0.7*cm, PAGE_W - 2*MARGIN - 0.7*cm])
    ci_table.setStyle(TableStyle([
        ("ROWBACKGROUNDS",(0, 0), (-1, -1), [C_WHITE, C_SLATE_50]),
        ("GRID",          (0, 0), (-1, -1), 0.4, C_SLATE_200),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(ci_table)
    story.append(Spacer(1, 0.4 * cm))

    # Deployment callout
    dep_data = [[Paragraph(
        "🚀  <b>Deployed on Render</b> with <b>TZ=Asia/Kolkata</b> — "
        "IST cutoff enforced server-side, independent of client timezone.<br/>"
        "Persistent SQLite disk mount ensures orders survive every redeploy.",
        ParagraphStyle(
            "dep", fontName="Helvetica", fontSize=10,
            textColor=C_SLATE_700, leading=16,
        )
    )]]
    dep_table = Table(dep_data, colWidths=[PAGE_W - 2*MARGIN])
    dep_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), C_AMBER_BG),
        ("BOX",           (0, 0), (-1, -1), 0.8, colors.HexColor("#FEF3C7")),
        ("TOPPADDING",    (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 14),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
    ]))
    story.append(dep_table)

    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "Annapoorna Tiffin Centre • Mysuru  |  Smart Lunch Order Management System",
        st["footer"],
    ))

    return story


# ── Main ────────────────────────────────────────────────────────────────────

def generate(output_path: str = "pitch.pdf") -> None:
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        title="Annapoorna Tiffin Centre – Pitch Deck",
        author="Smart Lunch Order Management System",
    )

    styles = make_styles()
    story  = build_story(styles)
    doc.build(story)
    print(f"[OK] Pitch PDF generated → {output_path}")


if __name__ == "__main__":
    output = sys.argv[1] if len(sys.argv) > 1 else "pitch.pdf"
    generate(output)
