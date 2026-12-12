"""Build a clean academic PDF report from docs/rapport_erp_ensiasd.md using ReportLab."""

from __future__ import annotations

import re
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BASE_DIR = Path(__file__).resolve().parent.parent
MD_PATH = BASE_DIR / "docs" / "rapport_erp_ensiasd.md"
PDF_PATH = BASE_DIR / "docs" / "Rapport_Projet_ERP_ENSIASD.pdf"


def clean_inline(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`", r"<font name='Courier'>\1</font>", text)
    return text


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.grey)
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"ENSIASD Taroudant — Projet ERP Odoo | Page {doc.page}")
    canvas.restoreState()


def build_pdf() -> None:
    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle", parent=styles["Title"], fontSize=20, leading=24, textColor=colors.HexColor("#1F4E78"), spaceAfter=14
    )
    h2_style = ParagraphStyle(
        "H2", parent=styles["Heading2"], fontSize=14, leading=18, textColor=colors.HexColor("#1F4E78"), spaceBefore=14, spaceAfter=6, keepWithNext=1
    )
    h3_style = ParagraphStyle(
        "H3", parent=styles["Heading3"], fontSize=11.5, leading=15, textColor=colors.HexColor("#2E75B6"), spaceBefore=8, spaceAfter=4, keepWithNext=1
    )
    body_style = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10, leading=14, spaceAfter=5)
    bullet_style = ParagraphStyle("Bullet", parent=body_style, leftIndent=14, bulletIndent=4)
    caption_style = ParagraphStyle(
        "Caption", parent=body_style, fontSize=9, leading=12, alignment=TA_CENTER, textColor=colors.HexColor("#444444")
    )

    story = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line or line == "---":
            i += 1
            continue
        if line.startswith("# "):
            story.append(Paragraph(clean_inline(line[2:]), title_style))
            story.append(Spacer(1, 6))
        elif line.startswith("## "):
            story.append(Paragraph(clean_inline(line[3:]), h2_style))
        elif line.startswith("### "):
            story.append(Paragraph(clean_inline(line[4:]), h3_style))
        elif re.match(r"^!\[(.*)\]\((.+)\)$", line):
            caption, rel = re.match(r"^!\[(.*)\]\((.+)\)$", line).groups()
            img_path = MD_PATH.parent / rel
            img = Image(str(img_path))
            max_w, max_h = A4[0] - 4 * cm, 11 * cm
            ratio = min(max_w / img.imageWidth, max_h / img.imageHeight)
            img.drawWidth, img.drawHeight = img.imageWidth * ratio, img.imageHeight * ratio
            img.hAlign = "CENTER"
            story.append(KeepTogether([Spacer(1, 4), img, Spacer(1, 3), Paragraph(f"<i>{clean_inline(caption)}</i>", caption_style), Spacer(1, 8)]))
        elif line.startswith("|"):
            table_rows = []
            raw_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_str = lines[i].strip()
                if not re.match(r"^\|[\s:\-\|]+\|$", row_str):
                    raw = [c.strip() for c in row_str.strip("|").split("|")]
                    raw_rows.append(raw)
                    cells = [Paragraph(clean_inline(c), body_style) for c in raw]
                    table_rows.append(cells)
                i += 1
            if table_rows:
                col_count = len(table_rows[0])
                total_w = A4[0] - 4 * cm
                # Largeur proportionnelle au contenu le plus long de chaque colonne (bornée)
                weights = [min(max(max(len(r[c]) for r in raw_rows if c < len(r)), 19), 60) for c in range(col_count)]
                col_widths = [total_w * w / sum(weights) for w in weights]
                t = Table(table_rows, colWidths=col_widths, repeatRows=1)
                t.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
                            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F8FC")]),
                            ("LEFTPADDING", (0, 0), (-1, -1), 6),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )
                story.append(Spacer(1, 4))
                story.append(t)
                story.append(Spacer(1, 8))
            continue
        elif line.startswith("- ") or re.match(r"^\d+\.\s+", line):
            content = re.sub(r"^(-\s+|\d+\.\s+)", "", line)
            story.append(Paragraph(f"• {clean_inline(content)}", bullet_style))
        else:
            story.append(Paragraph(clean_inline(line), body_style))
        i += 1

    doc = SimpleDocTemplate(
        str(PDF_PATH), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm
    )
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"Generated PDF: {PDF_PATH}")


if __name__ == "__main__":
    build_pdf()
