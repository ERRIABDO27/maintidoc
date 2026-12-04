"""Extraction des éléments recherchables d'un document du corpus.

- PDF texte (PyMuPDF) : passages, tableaux (find_tables), figures (zone image + légende « Figure p.k »).
- PDF scanné : OCR de chaque page -> passages, et la page entière comme élément image.
- Photo : un élément image décrit par le titre et les éléments visuels de l'inventaire.
Toutes les pages sont rendues en PNG pour pouvoir être affichées (après contrôle d'accès).
"""
from __future__ import annotations

import io
import re
from pathlib import Path

import pymupdf
from PIL import Image

from .elements import Element, meta_element
from .ocr import OCR

MARGE_HAUT, MARGE_BAS = 50, 50          # bandeaux d'en-tête / pied de page des documents (points PDF)
TAILLE_PASSAGE = 900                    # caractères ; voir justification dans le README
RE_LEGENDE = re.compile(r"^(Figure|Tableau|Table)\s+(\d+\.\d+)\s+[–-]\s+(.*)", re.S)


def _png(pix: pymupdf.Pixmap) -> bytes:
    return pix.tobytes("png")


def _decouper(blocs: list[str], taille: int = TAILLE_PASSAGE) -> list[str]:
    """Regroupe des blocs consécutifs en passages d'au plus `taille` caractères, sans couper un bloc ;
    le dernier bloc d'un passage est répété en tête du suivant (chevauchement d'un bloc)."""
    passages, courant = [], []
    for b in blocs:
        if courant and sum(len(x) for x in courant) + len(b) > taille:
            passages.append("\n".join(courant))
            courant = [courant[-1]] if len(courant[-1]) < taille // 3 else []
        courant.append(b)
    if courant:
        passages.append("\n".join(courant))
    return passages


def _dans(b, zone, tol=2):
    return b[0] >= zone[0] - tol and b[1] >= zone[1] - tol and b[2] <= zone[2] + tol and b[3] <= zone[3] + tol


def _tableau_md(rows) -> str:
    rows = [[(c or "").replace("\n", " ").strip() for c in r] for r in rows if any(r)]
    if not rows:
        return ""
    lignes = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
    lignes += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(lignes)


def _legende_sous(zone, legendes, genre):
    """Légende du bon genre la plus proche sous la zone (figure ou tableau)."""
    cands = [(l["bbox"][1] - zone[3], l) for l in legendes if l["genre"] == genre and l["bbox"][1] >= zone[3] - 6]
    return min(cands, key=lambda c: c[0])[1] if cands else None


def extraire_pdf_texte(chemin: Path, doc: dict) -> tuple[list[Element], dict[int, bytes]]:
    did, meta = doc["document_id"], meta_element(doc)
    elements, pages_png = [], {}
    with pymupdf.open(chemin) as pdf:
        for pno, page in enumerate(pdf, start=1):
            h = page.rect.height
            pages_png[pno] = _png(page.get_pixmap(dpi=100))
            blocs = [b for b in page.get_text("blocks") if b[6] == 0 and b[3] > MARGE_HAUT and b[1] < h - MARGE_BAS]
            legendes = []
            for b in blocs:
                m = RE_LEGENDE.match(b[4].strip())
                if m:
                    legendes.append({"genre": "figure" if m.group(1) == "Figure" else "tableau", "numero": m.group(2),
                                     "texte": " ".join(b[4].split()), "bbox": b[:4]})
            zones_exclues = [l["bbox"] for l in legendes]

            for k, tab in enumerate(page.find_tables().tables, start=1):
                md = _tableau_md(tab.extract())
                if not md:
                    continue
                zones_exclues.append(tab.bbox)
                leg = _legende_sous(tab.bbox, legendes, "tableau")
                num = leg["numero"] if leg else f"{pno}.{k}x"
                elements.append(Element(f"{did}__p{pno}__tableau_{num.replace('.', '_')}", did, pno, "tableau",
                                        ((leg["texte"] + "\n") if leg else "") + md, meta, numero=num))

            for k, info in enumerate(page.get_image_info(), start=1):
                bbox = pymupdf.Rect(info["bbox"]) & page.rect
                if bbox.width < 40 or bbox.height < 40:
                    continue
                leg = _legende_sous(tuple(bbox), legendes, "figure")
                num = leg["numero"] if leg else f"{pno}.{k}x"
                elements.append(Element(f"{did}__p{pno}__figure_{num.replace('.', '_')}", did, pno, "figure",
                                        leg["texte"] if leg else f"Figure page {pno}", meta, numero=num,
                                        image_png=_png(page.get_pixmap(clip=bbox, dpi=150))))
                zones_exclues.append(tuple(bbox))

            textes = [" ".join(b[4].split()) for b in blocs if not any(_dans(b[:4], z) for z in zones_exclues)]
            for k, txt in enumerate(_decouper([t for t in textes if t]), start=1):
                elements.append(Element(f"{did}__p{pno}__passage_{k}", did, pno, "passage", txt, meta))
    return elements, pages_png


def extraire_pdf_scanne(chemin: Path, doc: dict, ocr: OCR) -> tuple[list[Element], dict[int, bytes]]:
    did, meta = doc["document_id"], meta_element(doc)
    elements, pages_png = [], {}
    with pymupdf.open(chemin) as pdf:
        for pno, page in enumerate(pdf, start=1):
            pix = page.get_pixmap(dpi=200)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            h = img.height
            # mêmes marges que pour les PDF texte, converties en pixels (200 dpi)
            lignes = [t for t, b in ocr.lire(img) if b[3] > MARGE_HAUT * 200 / 72 and b[1] < h - MARGE_BAS * 200 / 72]
            pages_png[pno] = _png(page.get_pixmap(dpi=100))
            for k, txt in enumerate(_decouper(lignes), start=1):
                elements.append(Element(f"{did}__p{pno}__passage_{k}", did, pno, "passage", txt, meta, source_ocr=True))
            elements.append(Element(f"{did}__p{pno}__page", did, pno, "page", " ".join(lignes)[:1500], meta,
                                    source_ocr=True, image_png=pages_png[pno]))
    return elements, pages_png


def extraire_photo(chemin: Path, doc: dict) -> tuple[list[Element], dict[int, bytes]]:
    img = Image.open(chemin).convert("RGB")
    img.thumbnail((1280, 1280))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png = buf.getvalue()
    texte = f"Photo : {doc['titre']}. Éléments visibles : {doc['elements_visuels']}. Équipement {', '.join(doc['equipement_id'])}."
    el = Element(f"{doc['document_id']}__p1__photo", doc["document_id"], 1, "photo", texte, meta_element(doc), image_png=png)
    return [el], {1: png}


def extraire(chemin: Path, doc: dict, ocr: OCR | None) -> tuple[list[Element], dict[int, bytes]]:
    if doc["format"] == "pdf_scanne":
        if ocr is None:
            raise ValueError(f"{doc['document_id']} est scanné : un moteur OCR est requis")
        return extraire_pdf_scanne(chemin, doc, ocr)
    if doc["format"] == "image":
        return extraire_photo(chemin, doc)
    return extraire_pdf_texte(chemin, doc)
