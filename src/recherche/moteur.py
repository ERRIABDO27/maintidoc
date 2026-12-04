"""Recherche multimodale filtrée par groupe et fusion RRF.

Pour une question (et éventuellement une photo) :
  1. recherche textuelle (BGE-M3) dans la collection texte ;
  2. recherche visuelle texte -> image (encodeur CLIP) dans la collection images ;
  3. si une photo est fournie : recherche image -> image ;
  4. fusion des listes par Reciprocal Rank Fusion pondérée : score(d) = somme w_i / (k + rang_i(d)), k = 60.
     Poids par défaut : texte 1, listes visuelles 0,5 (le texte reste le signal principal ; un RRF à poids égaux
     laissait les photos du corpus et les pages scannées évincer les tableaux pertinents, cf. rapport L2).
Le filtre de groupes est passé à Qdrant dans chaque requête : il s'applique AVANT le classement.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from PIL import Image
from qdrant_client import QdrantClient

from ..acces.controle import filtre_groupes

K_RRF = 60
PROFONDEUR = 20          # candidats demandés à chaque recherche avant fusion
MODES = ("texte", "fusion")
POIDS_DEFAUT = {"texte": 1.0, "image": 0.5, "photo": 0.5}


@dataclass
class Resultat:
    element_id: str
    document_id: str
    titre: str
    page: int
    type_element: str
    extrait: str
    score: float
    image_key: str | None
    sources: dict = field(default_factory=dict)   # rang obtenu dans chaque liste (texte, image, photo)


def rrf(listes: dict[str, list[str]], k: int = K_RRF, poids: dict[str, float] | None = None) -> list[tuple[str, float, dict]]:
    """Fusionne des listes classées d'identifiants. Renvoie (id, score, {liste: rang}) trié par score."""
    scores, rangs = {}, {}
    for nom, ids in listes.items():
        w = 1.0 if poids is None else poids.get(nom, 1.0)
        for r, i in enumerate(ids, start=1):
            scores[i] = scores.get(i, 0.0) + w / (k + r)
            rangs.setdefault(i, {})[nom] = r
    return sorted(((i, s, rangs[i]) for i, s in scores.items()), key=lambda x: -x[1])


class MoteurRecherche:
    def __init__(self, client: QdrantClient, enc_texte, enc_image, col_texte: str, col_images: str,
                 poids: dict[str, float] | None = None):
        self.client, self.enc_texte, self.enc_image = client, enc_texte, enc_image
        self.poids = POIDS_DEFAUT if poids is None else poids
        self.col_texte, self.col_images = col_texte, col_images

    def _chercher(self, collection, vecteur, filtre, limite):
        return self.client.query_points(collection, query=vecteur.tolist(), query_filter=filtre, limit=limite,
                                        with_payload=True).points

    def rechercher(self, question: str, groupes: list[str], photo: Image.Image | None = None, mode: str = "fusion",
                   k: int = 5) -> list[Resultat]:
        if mode not in MODES:
            raise ValueError(f"mode inconnu : {mode}")
        filtre = filtre_groupes(groupes)
        listes, payloads = {}, {}

        if question.strip():
            pts = self._chercher(self.col_texte, self.enc_texte.encoder([question])[0], filtre, PROFONDEUR)
            listes["texte"] = [p.payload["element_id"] for p in pts]
            payloads.update({p.payload["element_id"]: p.payload for p in pts})
            if mode == "fusion":
                pts = self._chercher(self.col_images, self.enc_image.encoder_textes([question])[0], filtre, PROFONDEUR)
                listes["image"] = [p.payload["element_id"] for p in pts]
                payloads.update({p.payload["element_id"]: p.payload for p in pts})
        if photo is not None and mode == "fusion":
            pts = self._chercher(self.col_images, self.enc_image.encoder_images([photo])[0], filtre, PROFONDEUR)
            listes["photo"] = [p.payload["element_id"] for p in pts]
            payloads.update({p.payload["element_id"]: p.payload for p in pts})

        resultats = []
        for eid, score, rangs in rrf(listes, poids=self.poids)[:k]:
            p = payloads[eid]
            resultats.append(Resultat(eid, p["document_id"], p.get("titre", ""), p["page"], p["type_element"],
                                      p.get("texte", "")[:400], round(score, 5), p.get("image_key"), rangs))
        return resultats
