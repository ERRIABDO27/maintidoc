"""Moteur de rendu des documents synthétiques (reportlab).

Chaque document est décrit par une liste explicite de pages ; chaque page est
une liste de blocs. Le moteur numérote figures et tableaux sous la forme
« Figure <page>.<k> » / « Tableau <page>.<k> » et renvoie la liste des éléments
visuels avec leur page réelle, ce qui alimente l'inventaire sans saisie manuelle.
"""
from __future__ import annotations

import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import fitz  # PyMuPDF
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

FONTS = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("Arial", str(FONTS / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONTS / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Italic", str(FONTS / "ariali.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic")

_base = getSampleStyleSheet()
ST = {
    "p": ParagraphStyle("p", parent=_base["Normal"], fontName="Arial", fontSize=9.5, leading=13, spaceAfter=5),
    "h": ParagraphStyle("h", parent=_base["Heading2"], fontName="Arial-Bold", fontSize=13, leading=16,
                        spaceBefore=4, spaceAfter=6, textColor=colors.HexColor("#1F3A5F")),
    "h3": ParagraphStyle("h3", parent=_base["Heading3"], fontName="Arial-Bold", fontSize=10.5, leading=13,
                         spaceBefore=4, spaceAfter=3),
    "cap": ParagraphStyle("cap", parent=_base["Normal"], fontName="Arial-Italic", fontSize=8.5, leading=11,
                          alignment=TA_CENTER, spaceAfter=8),
    "cell": ParagraphStyle("cell", parent=_base["Normal"], fontName="Arial", fontSize=8.3, leading=10.2),
    "cellb": ParagraphStyle("cellb", parent=_base["Normal"], fontName="Arial-Bold", fontSize=8.3, leading=10.2),
    "warn": ParagraphStyle("warn", parent=_base["Normal"], fontName="Arial-Bold", fontSize=9, leading=12,
                           textColor=colors.HexColor("#8A1C1C")),
    "title": ParagraphStyle("title", parent=_base["Title"], fontName="Arial-Bold", fontSize=22, leading=28,
                            textColor=colors.HexColor("#1F3A5F")),
    "sub": ParagraphStyle("sub", parent=_base["Normal"], fontName="Arial", fontSize=12, leading=16,
                          alignment=TA_CENTER),
}


@dataclass
class Doc:
    document_id: str
    titre: str
    version: str           # ex. "v1.2 (2025-03)"
    entete: str            # bandeau haut de page (fabricant ou service)
    pages: list[list[tuple]]
    langue: str = "fr"
    elements: list[dict] = field(default_factory=list)


# --- blocs -----------------------------------------------------------------
def H(t): return ("h", t)
def H3(t): return ("h3", t)
def P(t): return ("p", t)
def UL(items): return ("ul", items)
def WARN(t): return ("warn", t)
def TAB(caption, rows, widths=None): return ("table", caption, rows, widths)
def FIG(caption, drawer: Callable[[Path], None], width_cm=15.0): return ("fig", caption, drawer, width_cm)
def COVER(**kw): return ("cover", kw)
def SP(h=0.3): return ("sp", h)


def _table(rows, widths):
    data = [[Paragraph(str(c), ST["cellb"] if i == 0 else ST["cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * cm for w in widths] if widths else None, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F2")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#8C9BAB")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def render(doc: Doc, out_pdf: Path) -> Doc:
    """Construit le PDF et remplit doc.elements (type, numéro, page, légende)."""
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="mdoc_"))
    story, elements = [], []
    n_pages = len(doc.pages)
    lab_fig = "Figure" if doc.langue == "fr" else "Figure"
    lab_tab = "Tableau" if doc.langue == "fr" else "Table"

    for pno, page in enumerate(doc.pages, start=1):
        nf = nt = 0
        for blk in page:
            kind = blk[0]
            if kind == "h":
                story.append(Paragraph(blk[1], ST["h"]))
            elif kind == "h3":
                story.append(Paragraph(blk[1], ST["h3"]))
            elif kind == "p":
                story.append(Paragraph(blk[1], ST["p"]))
            elif kind == "warn":
                t = Table([[Paragraph(blk[1], ST["warn"])]], colWidths=[17 * cm])
                t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.2, colors.HexColor("#C0392B")),
                                       ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FDECEA")),
                                       ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
                story += [t, Spacer(1, 6)]
            elif kind == "ul":
                for it in blk[1]:
                    story.append(Paragraph("• " + it, ST["p"]))
            elif kind == "sp":
                story.append(Spacer(1, blk[1] * cm))
            elif kind == "table":
                nt += 1
                num = f"{pno}.{nt}"
                cap = Paragraph(f"{lab_tab} {num} – {blk[1]}", ST["cap"])
                story.append(KeepTogether([_table(blk[2], blk[3]), Spacer(1, 3), cap]))
                elements.append({"type": "tableau", "numero": num, "page": pno, "legende": blk[1]})
            elif kind == "fig":
                nf += 1
                num = f"{pno}.{nf}"
                png = tmp / f"fig_{num}.png"
                blk[2](png)
                img = Image(str(png))
                w = blk[3] * cm
                img.drawHeight = img.drawHeight * w / img.drawWidth
                img.drawWidth = w
                cap = Paragraph(f"{lab_fig} {num} – {blk[1]}", ST["cap"])
                story.append(KeepTogether([img, cap]))
                elements.append({"type": "figure", "numero": num, "page": pno, "legende": blk[1]})
            elif kind == "cover":
                kw = blk[1]
                story += [Spacer(1, 3.5 * cm), Paragraph(kw["titre"], ST["title"]), Spacer(1, 0.6 * cm),
                          Paragraph(kw.get("sous_titre", ""), ST["sub"]), Spacer(1, 1.2 * cm)]
                infos = kw.get("infos", [])
                if infos:
                    story.append(_table([["Rubrique" if doc.langue == "fr" else "Item",
                                          "Valeur" if doc.langue == "fr" else "Value"]] + infos, [6, 9]))
                if kw.get("note"):
                    story += [Spacer(1, 1 * cm), Paragraph(kw["note"], ST["p"])]
        if pno < n_pages:
            story.append(PageBreak())

    lab_page = "Page" if doc.langue == "fr" else "Page"

    def decor(canvas, d):
        canvas.saveState()
        canvas.setFont("Arial-Bold", 8)
        canvas.setFillColor(colors.HexColor("#1F3A5F"))
        canvas.drawString(2 * cm, A4[1] - 1.2 * cm, doc.entete)
        canvas.setFont("Arial", 8)
        canvas.drawRightString(A4[0] - 2 * cm, A4[1] - 1.2 * cm, f"Réf. {doc.document_id} – {doc.version}")
        canvas.setStrokeColor(colors.HexColor("#8C9BAB"))
        canvas.line(2 * cm, A4[1] - 1.35 * cm, A4[0] - 2 * cm, A4[1] - 1.35 * cm)
        canvas.line(2 * cm, 1.5 * cm, A4[0] - 2 * cm, 1.5 * cm)
        canvas.drawString(2 * cm, 1.1 * cm, doc.titre[:95])
        canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"{lab_page} {d.page} / {n_pages}")
        canvas.setFont("Arial-Italic", 6.5)
        canvas.drawCentredString(A4[0] / 2, 0.6 * cm,
                                 "Document synthétique – projet pédagogique MaintiDoc – EMSI 2026"
                                 if doc.langue == "fr" else
                                 "Synthetic document – MaintiDoc teaching project – EMSI 2026")
        canvas.restoreState()

    SimpleDocTemplate(str(out_pdf), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.9 * cm, bottomMargin=2 * cm, title=doc.titre,
                      author="MaintiDoc (synthétique)").build(story, onFirstPage=decor, onLaterPages=decor)

    # Vérification : le PDF a exactement le nombre de pages prévu et chaque légende est sur sa page.
    with fitz.open(out_pdf) as pdf:
        if pdf.page_count != n_pages:
            raise RuntimeError(f"{doc.document_id}: {pdf.page_count} pages produites au lieu de {n_pages}")
        for el in elements:
            lab = lab_fig if el["type"] == "figure" else lab_tab
            if f"{lab} {el['numero']}" not in pdf[el["page"] - 1].get_text():
                raise RuntimeError(f"{doc.document_id}: {lab} {el['numero']} absente de la page {el['page']}")
    doc.elements = elements
    return doc
