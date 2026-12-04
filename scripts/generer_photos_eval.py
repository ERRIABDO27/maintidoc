"""Photos de requête pour l'évaluation (eval/photos/) : nouvelles prises de vue des mêmes équipements
(autre graine, perspective, éclairage, cadrage, afficheur), distinctes des photos du corpus."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from corpus_gen import photos as PH  # noqa: E402
from corpus_gen.referentiel import EQUIPEMENTS  # noqa: E402

OUT = ROOT / "eval" / "photos"
P = [("V1", "off", "Marche"), ("V2", "orange", "Avertissement"), ("V3", "off", "Défaut")]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    e = EQUIPEMENTS["POMPE-A-01"]
    PH.photo_panneau(OUT / "q_pompe_a_orange.jpg", "FLUVEX", "PC-2", "POMPE-A-01", P, "P-02 ASPI", seed=101,
                     perspective=0.11, lumiere=0.85, flou=1.2, recadrage=(100, 80, 1500, 1050))
    PH.photo_panneau(OUT / "q_pompe_b_rouge.jpg", "FLUVEX", "PC-2", "POMPE-B-02",
                     [("V1", "off", "Marche"), ("V2", "off", "Avertissement"), ("V3", "rouge", "Défaut")],
                     "P-01 SURP", seed=102, perspective=0.09, lumiere=1.1)
    PH.photo_panneau(OUT / "q_comp_a_orange_fixe.jpg", "PNEUMALIS", "Logik-2", "COMP-A-01",
                     [("L1", "vert", "En charge"), ("L2", "orange", "Maintenance"), ("L3", "off", "Défaut")],
                     "C-04 SEP", seed=103, perspective=0.08, lumiere=0.9)
    PH.photo_panneau(OUT / "q_comp_b_orange_temp.jpg", "PNEUMALIS", "Logik-2", "COMP-B-02",
                     [("L1", "off", "En charge"), ("L2", "orange", "Maintenance"), ("L3", "off", "Défaut")],
                     "C-01 107°C", seed=104, perspective=0.1, lumiere=1.05)
    # cas ambigu : gros plan sur le voyant orange, sans marque ni afficheur lisibles
    PH.photo_panneau(OUT / "q_voyant_orange_gros_plan.jpg", "PNEUMALIS", "Logik-2", "COMP-B-02",
                     [("L1", "off", "En charge"), ("L2", "orange", "Maintenance"), ("L3", "off", "Défaut")],
                     "        ", seed=105, perspective=0.05, flou=2.5, recadrage=(250, 420, 1150, 1000))
    PH.photo_separateur(OUT / "q_separateur.jpg", "AV-30 / SEP-30", seed=106, perspective=0.1, lumiere=0.9)
    PH.photo_plaque(OUT / "q_plaque_pompe_a.jpg",
                    ["FLUVEX  CP-50", f"N° série : {e['serie']}", f"Q = {e['debit']} m³/h   H = {e['hmt']} m",
                     f"P = {e['puissance']}   n = {e['vitesse']} tr/min", f"Pmax = {e['pmax']} bar   Tmax = {e['tmax']} °C",
                     f"Garniture {e['garniture']}   Huile {e['huile']}", f"Année {e['annee']}   Masse {e['masse']} kg"],
                    seed=107, perspective=0.1, flou=1.3, lumiere=0.85)
    print(sorted(p.name for p in OUT.glob("*.jpg")))


if __name__ == "__main__":
    main()
