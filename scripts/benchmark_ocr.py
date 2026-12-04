"""Benchmark OCR : EasyOCR vs RapidOCR sur les pages des PDF scannés du corpus.

Vérité terrain : eval/ocr_verite/<document_id>_p<n>.txt (texte exact des pages avant numérisation simulée).
Mesures :
  - CER ligne (critère de décision) : pour chaque ligne de référence, 1 - similarité de Levenshtein normalisée avec
    la ligne OCR la plus proche, moyenne pondérée par la longueur. Insensible à l'ordre de lecture et au texte
    supplémentaire (étiquettes des graphiques, absentes de la vérité terrain) ;
  - CER strict sur la page entière (pénalise aussi l'ordre de lecture) ;
  - rappel lexical (mots de la référence retrouvés) ; part des valeurs numériques
retrouvées (couples, périodicités, températures : l'erreur la plus grave en maintenance), temps moyen par page
(après une page d'échauffement), mémoire (RAM du processus et pic GPU).

    python scripts/benchmark_ocr.py
Sorties : eval/benchmark_ocr.json et lignes « OCR » de eval/benchmark_outils.csv.
"""
from __future__ import annotations

import gc
import io
import json
import re
from collections import Counter
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import psutil  # noqa: E402
import pymupdf  # noqa: E402
import torch  # noqa: E402
from PIL import Image  # noqa: E402
from rapidfuzz.distance import Levenshtein  # noqa: E402

from scripts.benchmark_commun import ecrire_lignes  # noqa: E402
from src import config  # noqa: E402
from src.ingestion.elements import lire_inventaire  # noqa: E402
from src.ingestion.ocr import creer_ocr  # noqa: E402

VERITE = ROOT / "eval" / "ocr_verite"
OUTILS = {
    "easyocr": dict(outil="EasyOCR", version="1.7.2", modele="CRAFT + CRNN latin (fr, en), GPU",
                    licence="Apache-2.0"),
    "rapidocr": dict(outil="RapidOCR (onnxruntime)", version="1.4.4", modele="PP-OCR (det + rec) ONNX, CPU",
                     licence="Apache-2.0 (modèles PaddleOCR Apache-2.0)"),
}


def normaliser(t: str) -> str:
    t = t.replace("•", " ").replace("’", "'").replace("–", "-")
    return re.sub(r"\s+", " ", t).strip()


def cer_lignes(ref: str, hyp: str) -> float:
    lignes_h = [normaliser(l) for l in hyp.splitlines() if l.strip()]
    tot = err = 0
    for l in (normaliser(x) for x in ref.splitlines() if x.strip()):
        sim = max((Levenshtein.normalized_similarity(l, h) for h in lignes_h), default=0.0)
        tot += len(l); err += (1 - sim) * len(l)
    return err / max(tot, 1)


def rappel_mots(ref: str, hyp: str) -> float:
    r, h = Counter(re.findall(r"\w+", ref.lower())), Counter(re.findall(r"\w+", hyp.lower()))
    return sum((r & h).values()) / max(sum(r.values()), 1)


def nombres(t: str) -> list[str]:
    return re.findall(r"\d+(?:[.,]\d+)?", t)


def pages_scannees() -> list[tuple[str, int, Image.Image, str]]:
    inv = lire_inventaire(config.CORPUS / "inventaire.csv")
    out = []
    for did, doc in inv.items():
        if doc["format"] != "pdf_scanne":
            continue
        with pymupdf.open(config.CORPUS / doc["fichier"]) as pdf:
            for i, page in enumerate(pdf, start=1):
                img = Image.open(io.BytesIO(page.get_pixmap(dpi=200).tobytes("png"))).convert("RGB")
                out.append((did, i, img, (VERITE / f"{did}_p{i}.txt").read_text(encoding="utf-8")))
    return out


def mesurer(nom: str, pages) -> dict:
    proc = psutil.Process()
    gc.collect(); torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
    ram0 = proc.memory_info().rss
    t0 = time.perf_counter()
    moteur = creer_ocr(nom, gpu=True)
    chargement = time.perf_counter() - t0
    moteur.texte(pages[0][2])                                   # échauffement
    cers, cls, mots, nums, durees, detail = [], [], [], [], [], []
    for did, p, img, ref in pages:
        t0 = time.perf_counter()
        hyp = moteur.texte(img)
        durees.append(time.perf_counter() - t0)
        r, h = normaliser(ref), normaliser(hyp)
        cer = Levenshtein.distance(r, h) / max(len(r), 1)
        n_ref, n_hyp = nombres(r), nombres(h)
        trouves = sum(1 for x in n_ref if x in n_hyp)
        cl, rm = cer_lignes(ref, hyp), rappel_mots(ref, hyp)
        cers.append(cer); cls.append(cl); mots.append(rm); nums.append(trouves / max(len(n_ref), 1))
        detail.append({"page": f"{did}_p{p}", "cer_ligne": round(cl, 4), "cer_strict": round(cer, 4),
                       "rappel_mots": round(rm, 3), "nombres": f"{trouves}/{len(n_ref)}"})
    res = {"outil": nom, "pages": len(pages), "cer_ligne": round(sum(cls) / len(cls), 4),
           "cer_strict": round(sum(cers) / len(cers), 4), "rappel_mots": round(sum(mots) / len(mots), 4),
           "nombres_retrouves": round(sum(nums) / len(nums), 4),
           "temps_par_page_s": round(sum(durees) / len(durees), 3), "chargement_s": round(chargement, 1),
           "ram_mo": round((proc.memory_info().rss - ram0) / 2**20),
           "gpu_pic_mo": round(torch.cuda.max_memory_allocated() / 2**20), "detail": detail}
    del moteur
    return res


def main():
    pages = pages_scannees()
    resultats = [mesurer(n, pages) for n in ("easyocr", "rapidocr")]
    (ROOT / "eval" / "benchmark_ocr.json").write_text(json.dumps(resultats, indent=2, ensure_ascii=False), encoding="utf-8")
    meilleur = min(resultats, key=lambda r: r["cer_ligne"])["outil"]
    lignes = []
    for r in resultats:
        o = OUTILS[r["outil"]]
        lignes.append({
            "categorie": "OCR", "outil": o["outil"], "version": o["version"], "modele": o["modele"],
            "jeu_de_test": f"{r['pages']} pages scannées (3 documents), vérité terrain exacte",
            "qualite": (f"CER ligne {r['cer_ligne']:.1%} (strict {r['cer_strict']:.0%}) ; mots retrouvés "
                        f"{r['rappel_mots']:.0%} ; valeurs numériques retrouvées {r['nombres_retrouves']:.0%}"),
            "temps": f"{r['temps_par_page_s']:.2f} s/page (chargement {r['chargement_s']:.0f} s)",
            "memoire": f"RAM +{r['ram_mo']} Mo ; GPU pic {r['gpu_pic_mo']} Mo",
            "licence": o["licence"],
            "decision": "retenu (ingestion)" if r["outil"] == meilleur else "écarté (gardé en option OCR_MOTEUR)",
        })
    ecrire_lignes("OCR", lignes)
    print(json.dumps([{k: v for k, v in r.items() if k != "detail"} for r in resultats], indent=2, ensure_ascii=False))
    for r in resultats:
        print(r["outil"], r["detail"])


if __name__ == "__main__":
    main()
