"""Écriture partagée de eval/benchmark_outils.csv : chaque benchmark remplace les lignes de sa catégorie."""
from __future__ import annotations

import csv
from pathlib import Path

CSV = Path(__file__).resolve().parents[1] / "eval" / "benchmark_outils.csv"
COLONNES = ["categorie", "outil", "version", "modele", "jeu_de_test", "qualite", "temps", "memoire", "licence",
            "decision"]


def ecrire_lignes(categorie: str, lignes: list[dict]):
    existantes = []
    if CSV.exists():
        with CSV.open(encoding="utf-8") as f:
            existantes = [l for l in csv.DictReader(f) if l["categorie"] != categorie]
    with CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES)
        w.writeheader()
        w.writerows(existantes + lignes)
