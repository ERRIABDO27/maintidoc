"""Génère le corpus synthétique MaintiDoc et son inventaire.

    python scripts/generer_corpus.py --corpus corpus/

Produit : corpus/documents/famille_1|2/<document_id>.pdf, corpus/images/<document_id>.jpg,
corpus/inventaire.csv, et eval/ocr_verite/ (texte de référence des pages scannées
pour le benchmark OCR). L'inventaire est construit à partir des fichiers réellement
produits (nombre de pages, figures et tableaux avec leur page).
"""
from __future__ import annotations

import argparse
import csv
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import fitz  # noqa: E402

from corpus_gen import docs_compresseurs, docs_pompes  # noqa: E402
from corpus_gen.rendu import render  # noqa: E402
from corpus_gen.scan import scanner  # noqa: E402

COLONNES = ["document_id", "fichier", "titre", "famille_equipement", "equipement_id", "type_document", "version",
            "nb_pages", "langue", "format", "elements_visuels", "provenance", "licence", "genere_par_ia", "outil_ia",
            "verifie_par", "corrections", "groupe_acces", "usage_test", "remarques"]
OUTIL = "Claude Opus 5.5 via Claude Code (prompt {})"
VERIFIE_PAR = "a_completer"   # prénom du membre qui relit et valide le document


def _visuels(elements):
    if not elements:
        return "aucun"
    return " ; ".join(f"{'fig' if e['type'] == 'figure' else 'tableau'} {e['numero']} p.{e['page']}" for e in elements)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(ROOT / "corpus"))
    ap.add_argument("--verite-ocr", default=str(ROOT / "eval" / "ocr_verite"))
    args = ap.parse_args()
    corpus, verite = Path(args.corpus), Path(args.verite_ocr)
    for sub in ("documents", "images"):
        shutil.rmtree(corpus / sub, ignore_errors=True)
    shutil.rmtree(verite, ignore_errors=True)
    verite.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="mdoc_scan_"))
    lignes = []

    for module in (docs_pompes, docs_compresseurs):
        for doc, m in module.documents():
            rel = Path("documents") / m["dossier"] / f"{doc.document_id}.pdf"
            cible = corpus / rel
            if m["scanne"]:
                propre = render(doc, tmp / f"{doc.document_id}.pdf")
                with fitz.open(propre_path := tmp / f"{doc.document_id}.pdf") as pdf:
                    for i, page in enumerate(pdf, start=1):
                        (verite / f"{doc.document_id}_p{i}.txt").write_text(page.get_text(), encoding="utf-8")
                scanner(propre_path, cible, seed=len(lignes))
            else:
                render(doc, cible)
            lignes.append(dict(
                document_id=doc.document_id, fichier=rel.as_posix(), titre=doc.titre,
                famille_equipement=m["famille_equipement"], equipement_id=m["equipement_id"],
                type_document=m["type_document"], version=doc.version, nb_pages=len(doc.pages), langue=doc.langue,
                format="pdf_scanne" if m["scanne"] else "pdf_texte", elements_visuels=_visuels(doc.elements),
                provenance="synthetique", licence="synthetique", genere_par_ia="oui", outil_ia=OUTIL.format(m["prompt"]),
                verifie_par=VERIFIE_PAR, corrections=m["corrections"], groupe_acces=m["groupe_acces"],
                usage_test=m["usage_test"], remarques=m["remarques"]))
            print(f"[doc] {rel}  ({len(doc.pages)} p.)")
        for doc_id, fn, m in module.images():
            rel = Path("images") / f"{doc_id}.jpg"
            fn(corpus / rel)
            lignes.append(dict(
                document_id=doc_id, fichier=rel.as_posix(), titre=m["titre"], famille_equipement=m["famille_equipement"],
                equipement_id=m["equipement_id"], type_document="photo", version=m["version"], nb_pages=1, langue="fr",
                format="image", elements_visuels=m["elements_visuels"], provenance="synthetique", licence="synthetique",
                genere_par_ia="oui", outil_ia=OUTIL.format(m["prompt"]), verifie_par=VERIFIE_PAR,
                corrections=m["corrections"], groupe_acces=m["groupe_acces"], usage_test=m["usage_test"],
                remarques=m["remarques"]))
            print(f"[img] {rel}")

    with open(corpus / "inventaire.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES)
        w.writeheader()
        w.writerows(lignes)

    # Contrôle : chaque fichier du corpus figure dans l'inventaire, et inversement.
    fichiers = {p.relative_to(corpus).as_posix() for p in corpus.rglob("*") if p.is_file()
                and p.suffix in (".pdf", ".jpg", ".png")}
    inv = {l["fichier"] for l in lignes}
    assert fichiers == inv, f"écart inventaire/fichiers : {fichiers ^ inv}"
    print(f"\n{len(lignes)} documents, inventaire cohérent avec le dossier.")


if __name__ == "__main__":
    main()
