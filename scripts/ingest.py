"""Relance toute l'ingestion depuis le dossier du corpus.

    python scripts/ingest.py --corpus corpus/ [--reinitialiser] [--encodeur-image clip-multilingue|siglip2] [--ocr easyocr|rapidocr]

Étapes : lecture de inventaire.csv -> extraction (PyMuPDF / OCR) -> stockage (PostgreSQL + MinIO)
-> embeddings (BGE-M3 + encodeur texte-image) -> Qdrant. Les statistiques sont écrites dans data/ingestion_stats.json.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qdrant_client import QdrantClient  # noqa: E402

from src import config  # noqa: E402
from src.indexation.encodeurs import EncodeurTexte, creer_encodeur_image  # noqa: E402
from src.indexation.index_qdrant import creer_collections, indexer  # noqa: E402
from src.ingestion.elements import lire_inventaire  # noqa: E402
from src.ingestion.extraction import extraire  # noqa: E402
from src.ingestion.ocr import creer_ocr  # noqa: E402
from src.stockage.depot import DepotPgMinio  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(config.CORPUS))
    ap.add_argument("--encodeur-image", default=config.ENCODEUR_IMAGE)
    ap.add_argument("--ocr", default=config.OCR_MOTEUR)
    ap.add_argument("--reinitialiser", action="store_true", help="vide les collections et les tables avant ingestion")
    a = ap.parse_args()
    corpus = Path(a.corpus)
    t0 = time.perf_counter()
    stats = {"corpus": str(corpus), "ocr": a.ocr, "encodeur_texte": config.EMBED_TEXTE, "encodeur_image": a.encodeur_image}

    inv = lire_inventaire(corpus / "inventaire.csv")
    manquants = [d["fichier"] for d in inv.values() if not (corpus / d["fichier"]).exists()]
    if manquants:
        sys.exit(f"Fichiers de l'inventaire introuvables : {manquants}")

    depot = DepotPgMinio(config.PG_DSN, config.MINIO_ENDPOINT, config.MINIO_ACCESS_KEY, config.MINIO_SECRET_KEY,
                         config.MINIO_BUCKET)
    depot.initialiser(reinitialiser=a.reinitialiser)
    ocr = creer_ocr(a.ocr, gpu=config.DEVICE == "cuda") if any(d["format"] == "pdf_scanne" for d in inv.values()) else None

    # 1. extraction + stockage
    t = time.perf_counter()
    elements = []
    for did, doc in inv.items():
        chemin = corpus / doc["fichier"]
        els, pages = extraire(chemin, doc, ocr)
        depot.enregistrer_document(doc, chemin.read_bytes())
        for pno, png in pages.items():
            depot.enregistrer_page(did, pno, png)
        for el in els:
            depot.enregistrer_element(el)
        elements += els
        print(f"[extraction] {did:45s} {len(els):3d} éléments")
    stats["temps_extraction_s"] = round(time.perf_counter() - t, 1)
    stats["elements_par_type"] = dict(collections.Counter(e.type_element for e in elements))
    stats["nb_documents"], stats["nb_elements"] = len(inv), len(elements)
    del ocr

    # 2. embeddings + Qdrant
    client = QdrantClient(url=config.QDRANT_URL)
    t = time.perf_counter()
    enc_t = EncodeurTexte(config.EMBED_TEXTE, device=config.DEVICE)
    enc_i = creer_encodeur_image(a.encodeur_image, device=config.DEVICE)
    stats["temps_chargement_modeles_s"] = round(time.perf_counter() - t, 1)
    creer_collections(client, config.COLLECTION_TEXTE, enc_t.dim, config.COLLECTION_IMAGES, enc_i.dim,
                      reinitialiser=a.reinitialiser)
    t = time.perf_counter()
    n_t, n_i = indexer(client, elements, enc_t, enc_i, config.COLLECTION_TEXTE, config.COLLECTION_IMAGES)
    stats["temps_indexation_s"] = round(time.perf_counter() - t, 1)
    stats["points_texte"], stats["points_images"] = n_t, n_i
    stats["temps_total_s"] = round(time.perf_counter() - t0, 1)

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "ingestion_stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
