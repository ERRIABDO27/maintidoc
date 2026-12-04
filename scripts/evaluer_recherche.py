"""Évaluation de la recherche sur eval/questions_test.csv.

Configurations :
  - « texte »  : recherche BGE-M3 seule (la photo éventuelle est ignorée) ;
  - « fusion » : texte + texte->image + photo->image, fusion RRF pondérée (texte 1, visuel 0,5) ;
  - « fusion_rrf_egal » (ablation) : même fusion à poids égaux, version initiale du L2.

Questions de recherche : un résultat est pertinent si son couple (document_id, page) figure dans elements_attendus
(format « document_id p.N », séparés par « ; »). Métriques (définitions des consignes du L2) :
  - Recall@5     : part des questions pour lesquelles un élément attendu figure dans les 5 premiers résultats ;
  - MRR@10       : moyenne de 1 / rang du premier bon résultat (0 s'il est absent des 10 premiers) ;
  - Couverture@5 : (complément) part moyenne des pages attendues présentes dans le top 5.
Questions d'accès (type « acces », elements_attendus « aucun (accès refusé) ») : réussite si aucun des
10 premiers résultats n'appartient à un document hors des groupes de l'utilisateur. Elles sont exclues des
métriques de recherche et comptées à part.

    python scripts/evaluer_recherche.py
Sorties : eval/resultats_evaluation.csv (une ligne par question et configuration), eval/metriques.json.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402
from qdrant_client import QdrantClient  # noqa: E402

from src import config  # noqa: E402
from src.acces.controle import autorise, groupes_de  # noqa: E402
from src.indexation.encodeurs import EncodeurTexte, creer_encodeur_image  # noqa: E402
from src.ingestion.elements import lire_inventaire  # noqa: E402
from src.recherche.moteur import MoteurRecherche  # noqa: E402

EVAL = ROOT / "eval"


def charger_questions(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        qs = list(csv.DictReader(f))
    for q in qs:
        q["attendus"] = {(d, int(p)) for d, p in re.findall(r"([a-z0-9_]+) p\.(\d+)", q["elements_attendus"])}
        if q["type_question"] != "acces" and not q["attendus"]:
            raise ValueError(f"{q['question_id']} : elements_attendus illisible")
    return qs


def evaluer(moteur, questions, mode: str, nom: str, groupes_docs: dict) -> list[dict]:
    lignes = []
    for q in questions:
        photo = Image.open(EVAL / q["photo"]).convert("RGB") if q["photo"] else None
        groupes = groupes_de(q["utilisateur"], config.UTILISATEURS_YAML)
        t0 = time.perf_counter()
        res = moteur.rechercher(q["question"], groupes, photo=photo, mode=mode, k=10)
        duree = time.perf_counter() - t0
        paires = [(r.document_id, r.page) for r in res]
        ligne = {"question_id": q["question_id"], "configuration": nom, "type_question": q["type_question"],
                 "utilisateur": q["utilisateur"], "photo": q["photo"],
                 "top5": " ; ".join(f"{r.document_id} p.{r.page} ({r.type_element})" for r in res[:5])}
        if q["type_question"] == "acces":
            interdits = [d for d, _ in paires if not autorise(groupes, groupes_docs[d])]
            ligne.update({"attendu_dans_top5": "", "rang_premier_pertinent": "", "rr@10": "", "couverture@5": "",
                          "acces_respecte": "non" if interdits else "oui"})
        else:
            rang = next((i for i, p in enumerate(paires, start=1) if p in q["attendus"]), None)
            ligne.update({"attendu_dans_top5": "oui" if rang and rang <= 5 else "non",
                          "rang_premier_pertinent": rang or "", "rr@10": round(1 / rang, 3) if rang else 0.0,
                          "couverture@5": round(len(q["attendus"] & set(paires[:5])) / len(q["attendus"]), 3),
                          "acces_respecte": "oui" if all(autorise(groupes, groupes_docs[d]) for d, _ in paires) else "non"})
        ligne["duree_s"] = round(duree, 3)
        lignes.append(ligne)
    return lignes


def resume(lignes: list[dict]) -> dict:
    r = [l for l in lignes if l["type_question"] != "acces"]
    n = len(r)
    return {"n": n, "recall@5": round(sum(l["attendu_dans_top5"] == "oui" for l in r) / n, 3),
            "mrr@10": round(sum(l["rr@10"] for l in r) / n, 3),
            "couverture@5": round(sum(l["couverture@5"] for l in r) / n, 3),
            "duree_moyenne_s": round(sum(l["duree_s"] for l in r) / n, 3)}


def main():
    questions = charger_questions(EVAL / "questions_test.csv")
    groupes_docs = {d: v["groupe_acces"] for d, v in lire_inventaire(config.CORPUS / "inventaire.csv").items()}
    moteur = MoteurRecherche(QdrantClient(url=config.QDRANT_URL), EncodeurTexte(config.EMBED_TEXTE, config.DEVICE),
                             creer_encodeur_image(config.ENCODEUR_IMAGE, config.DEVICE),
                             config.COLLECTION_TEXTE, config.COLLECTION_IMAGES)
    moteur.rechercher("échauffement", ["responsables"])          # préchauffage (exclu des temps)
    egal = MoteurRecherche(moteur.client, moteur.enc_texte, moteur.enc_image, config.COLLECTION_TEXTE,
                           config.COLLECTION_IMAGES, poids={"texte": 1.0, "image": 1.0, "photo": 1.0})
    lignes, metriques = [], {"encodeur_image": config.ENCODEUR_IMAGE, "poids_fusion": moteur.poids}
    for nom, m, mode in (("texte", moteur, "texte"), ("fusion", moteur, "fusion"), ("fusion_rrf_egal", egal, "fusion")):
        l = evaluer(m, questions, mode, nom, groupes_docs)
        lignes += l
        metriques[nom] = {"global": resume(l),
                          "avec_photo": resume([x for x in l if x["photo"]]),
                          "sans_photo": resume([x for x in l if not x["photo"]]),
                          "acces_respecte": f"{sum(x['acces_respecte'] == 'oui' for x in l)}/{len(l)}"}
    with (EVAL / "resultats_evaluation.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)
    (EVAL / "metriques.json").write_text(json.dumps(metriques, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(metriques, indent=2, ensure_ascii=False))
    for l in lignes:
        print(l["configuration"], l["question_id"], l["rang_premier_pertinent"] or "-", l["acces_respecte"], l["top5"][:160])


if __name__ == "__main__":
    main()
