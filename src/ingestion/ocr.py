"""OCR local des pages scannées. Deux moteurs, comparés par scripts/benchmark_ocr.py ;
le moteur retenu est choisi par la variable OCR_MOTEUR (easyocr par défaut)."""
from __future__ import annotations

import numpy as np
from PIL import Image


class OCR:
    """Interface commune : lire(image) -> liste de lignes (texte, (x0, y0, x1, y1)) en ordre de lecture."""

    def lire(self, image: Image.Image) -> list[tuple[str, tuple[float, float, float, float]]]:
        raise NotImplementedError

    def texte(self, image: Image.Image) -> str:
        return "\n".join(t for t, _ in self.lire(image))


def _ordonner(lignes):
    # tri par ligne (tolérance verticale de 12 px) puis de gauche à droite
    lignes = sorted(lignes, key=lambda l: (l[1][1], l[1][0]))
    out, courant, y_ref = [], [], None
    for t, b in lignes:
        if y_ref is not None and abs(b[1] - y_ref) > 12:
            out.append(courant); courant = []
        if not courant:
            y_ref = b[1]
        courant.append((t, b))
    if courant:
        out.append(courant)
    res = []
    for groupe in out:
        groupe.sort(key=lambda l: l[1][0])
        x0 = min(b[0] for _, b in groupe); y0 = min(b[1] for _, b in groupe)
        x1 = max(b[2] for _, b in groupe); y1 = max(b[3] for _, b in groupe)
        res.append((" ".join(t for t, _ in groupe), (x0, y0, x1, y1)))
    return res


class EasyOCRMoteur(OCR):
    nom = "easyocr"

    def __init__(self, gpu: bool = True):
        import easyocr
        self.reader = easyocr.Reader(["fr", "en"], gpu=gpu, verbose=False)

    def lire(self, image):
        res = self.reader.readtext(np.asarray(image.convert("RGB")), paragraph=False)
        lignes = [(t, (min(p[0] for p in bb), min(p[1] for p in bb), max(p[0] for p in bb), max(p[1] for p in bb)))
                  for bb, t, conf in res if conf > 0.2]
        return _ordonner(lignes)


class RapidOCRMoteur(OCR):
    nom = "rapidocr"

    def __init__(self, gpu: bool = False):
        from rapidocr_onnxruntime import RapidOCR
        self.engine = RapidOCR()

    def lire(self, image):
        res, _ = self.engine(np.asarray(image.convert("RGB")))
        lignes = [(t, (min(p[0] for p in bb), min(p[1] for p in bb), max(p[0] for p in bb), max(p[1] for p in bb)))
                  for bb, t, conf in (res or []) if float(conf) > 0.2]
        return _ordonner(lignes)


def creer_ocr(nom: str, gpu: bool = True) -> OCR:
    return {"easyocr": EasyOCRMoteur, "rapidocr": RapidOCRMoteur}[nom](gpu=gpu)
