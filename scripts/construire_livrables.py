"""Construit les archives de rendu avec les noms exacts exigés par les consignes.

    python scripts/construire_livrables.py --equipe ALAMI-IDRISSI --livrable 1
    python scripts/construire_livrables.py --equipe ALAMI-IDRISSI --livrable 2

<NomEquipe> : noms de famille en majuscules, sans accents ni espaces, ordre alphabétique, séparés par « - ».
Le marqueur NOMEQUIPE des sources Markdown est remplacé par ce nom. Sortie : livrables/L<n>_MaintiDoc_<equipe>.zip
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPOT = "https://github.com/ERRIABDO27/maintidoc"
TAGS = {2: "v0.2-L2"}
sys.path.insert(0, str(ROOT / "scripts"))
from construire_rapport import convertir  # noqa: E402


def _md_vers_pdf(src: Path, dst: Path, equipe: str, pied: str):
    tmp = Path(tempfile.mkdtemp()) / src.name
    texte = src.read_text(encoding="utf-8").replace("NOMEQUIPE", equipe)
    # les images relatives du rapport restent résolues depuis docs/rapports
    texte = re.sub(r"\]\((?!http)([^)]+\.png)\)", lambda m: f"]({(src.parent / m.group(1)).resolve().as_uri()})", texte)
    tmp.write_text(texte, encoding="utf-8")
    n = convertir(tmp, dst, pied.replace("NOMEQUIPE", equipe), diagrammes=None)
    print(f"  {dst.name} : {n} pages")


def _copier_txt(src: Path, dst: Path, equipe: str):
    dst.write_text(src.read_text(encoding="utf-8").replace("NOMEQUIPE", equipe), encoding="utf-8")


def _lien_github(racine: Path, nom: str, livrable: int):
    lignes = [DEPOT] + ([TAGS[livrable]] if livrable in TAGS else [])
    (racine / f"{nom}_LienGitHub.txt").write_text("\n".join(lignes) + "\n", encoding="utf-8")


def livrable1(equipe: str, racine: Path):
    _md_vers_pdf(ROOT / "docs/rapports/rapport_L1.md", racine / f"L1_MaintiDoc_{equipe}_Rapport.pdf", equipe,
                 "MaintiDoc – Livrable 1 – NOMEQUIPE")
    _copier_txt(ROOT / "docs/rapports/README_L1.md", racine / "README.md", equipe)
    corpus = racine / f"L1_MaintiDoc_{equipe}_Corpus"
    corpus.mkdir()
    for f in ("inventaire.csv", "prompts_corpus.md"):
        shutil.copy2(ROOT / "corpus" / f, corpus / f)
    for d in ("documents", "images"):
        shutil.copytree(ROOT / "corpus" / d, corpus / d)


def livrable2(equipe: str, racine: Path):
    _md_vers_pdf(ROOT / "docs/rapports/rapport_L2.md", racine / f"L2_MaintiDoc_{equipe}_Rapport.pdf", equipe,
                 "MaintiDoc – Livrable 2 – NOMEQUIPE")
    _md_vers_pdf(ROOT / "docs/veille/veille_rag.md", racine / f"L2_MaintiDoc_{equipe}_Veille.pdf", equipe,
                 "MaintiDoc – Veille RAG – NOMEQUIPE")
    _copier_txt(ROOT / "README.md", racine / "README.md", equipe)
    res = racine / f"L2_MaintiDoc_{equipe}_Resultats"
    (res / "captures").mkdir(parents=True)
    for src in ("eval/questions_test.csv", "eval/resultats_evaluation.csv", "corpus/inventaire.csv",
                "docs/veille/sources_veille.csv", "eval/benchmark_outils.csv"):
        shutil.copy2(ROOT / src, res / Path(src).name)
    for png in ("recherche_texte.png", "recherche_photo.png", "acces_refuse.png"):
        shutil.copy2(ROOT / "eval/captures" / png, res / "captures" / png)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--equipe", required=True)
    ap.add_argument("--livrable", type=int, choices=[1, 2], required=True)
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Z]+(-[A-Z]+)*", a.equipe):
        sys.exit("NomEquipe invalide : majuscules sans accents, séparées par « - » (ex. ALAMI-IDRISSI)")
    nom = f"L{a.livrable}_MaintiDoc_{a.equipe}"
    out = ROOT / "livrables"
    racine = Path(tempfile.mkdtemp()) / nom
    racine.mkdir(parents=True)
    print(f"Construction de {nom}.zip")
    (livrable1 if a.livrable == 1 else livrable2)(a.equipe, racine)
    _lien_github(racine, nom, a.livrable)
    out.mkdir(exist_ok=True)
    zip_path = shutil.make_archive(str(out / nom), "zip", root_dir=racine.parent, base_dir=nom)
    print(f"-> {zip_path}")


if __name__ == "__main__":
    main()
