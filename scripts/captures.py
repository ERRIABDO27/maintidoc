"""Captures d'écran du livrable 2 (eval/captures/), prises sur la page Streamlit avec Playwright.
Prérequis : API (port 8000) et Streamlit (port 8501) démarrés.

    python scripts/captures.py
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "eval" / "captures"
UI = "http://localhost:8501/"

CAPTURES = {
    "recherche_texte.png": (dict(user="tech_comp", q="Comment purger le séparateur du compresseur B ?", mode="fusion"),
                            "score RRF"),
    "recherche_photo.png": (dict(user="tech_pompes", q="Que signifie ce voyant ?", photo="q_pompe_a_orange.jpg",
                                 mode="fusion"), "score RRF"),
    "acces_refuse.png": (dict(user="tech_pompes", q="purge du séparateur du compresseur B",
                              ouvrir="proc_purge_separateur_b", page="1", k="2"), "Accès refusé"),
}


def rogner(chemin: Path, marge: int = 40):
    """Supprime le bas vide de la capture (Streamlit défile dans un conteneur interne : on capture haut, puis on rogne)."""
    im = Image.open(chemin).convert("RGB")
    a = np.asarray(im)[:, 320:]                                   # zone principale, hors barre latérale
    lignes = np.where((a < 245).any(axis=(1, 2)))[0]
    im.crop((0, 0, im.width, min(im.height, int(lignes.max()) + marge))).save(chemin)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        nav = p.chromium.launch()
        page = nav.new_page(viewport={"width": 1400, "height": 2300}, device_scale_factor=1)
        for nom, (params, attendu) in CAPTURES.items():
            page.goto(UI + "?" + urlencode(params))
            page.get_by_text(attendu).first.wait_for(timeout=120_000)
            page.wait_for_timeout(1000)
            # fin d'exécution du script Streamlit (l'indicateur « Stop » disparaît) : toutes les vignettes sont là
            page.wait_for_selector('[data-testid="stStatusWidget"]', state="detached", timeout=120_000)
            page.wait_for_timeout(1500)
            page.screenshot(path=str(OUT / nom), full_page=True)
            rogner(OUT / nom)
            print("ok", nom)
        nav.close()


if __name__ == "__main__":
    main()
