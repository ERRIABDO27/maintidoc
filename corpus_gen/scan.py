"""Simulation de documents scannés : chaque page est rasterisée, légèrement
tournée, bruitée et floutée, puis réinsérée comme image seule (aucune couche
texte), pour obliger la chaîne d'ingestion à passer par l'OCR.
"""
from __future__ import annotations

import io
from pathlib import Path

import fitz
import numpy as np
from PIL import Image, ImageFilter


def scanner(pdf_in: Path, pdf_out: Path, seed=0, dpi=130):
    rng = np.random.default_rng(seed)
    src = fitz.open(pdf_in)
    out = fitz.open()
    for page in src:
        pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY)
        img = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        img = img.rotate(rng.uniform(-1.3, 1.3), resample=Image.BICUBIC, expand=False, fillcolor=255)
        arr = np.asarray(img, float)
        arr = arr * rng.uniform(0.9, 0.97) + 10 + rng.normal(0, 9, arr.shape)
        arr += np.linspace(0, rng.uniform(8, 20), arr.shape[1])[None, :]   # ombre de reliure
        img = Image.fromarray(np.clip(arr, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.6))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=70)
        p = out.new_page(width=page.rect.width, height=page.rect.height)
        p.insert_image(p.rect, stream=buf.getvalue())
    out.set_metadata({"title": src.metadata.get("title", ""), "producer": "Scanner (simulé)"})
    pdf_out.parent.mkdir(parents=True, exist_ok=True)
    out.save(pdf_out, deflate=True)
    out.close(); src.close()
