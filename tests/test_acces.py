"""Tests du contrôle d'accès : un utilisateur ne voit jamais un document d'un autre groupe,
même quand sa question (ou sa photo) cible directement ce document.

Ces tests utilisent un Qdrant en mémoire et des encodeurs factices déterministes (sac de mots, couleur
moyenne) : ils vérifient la logique de filtrage indépendamment des modèles et des services Docker.
"""
from __future__ import annotations

import hashlib
import io
import re

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from qdrant_client import QdrantClient

from src import config
from src.api.main import creer_app
from src.indexation.index_qdrant import creer_collections, indexer
from src.ingestion.elements import Element
from src.recherche.moteur import MoteurRecherche
from src.stockage.depot import DepotMemoire

DIM = 64
POMPES = ["techniciens_pompes", "responsables"]
COMPS = ["techniciens_compresseurs", "responsables"]
RESP = ["responsables"]


def _sac_de_mots(t: str) -> np.ndarray:
    v = np.zeros(DIM)
    for mot in re.findall(r"\w+", t.lower()):
        v[int(hashlib.md5(mot.encode()).hexdigest(), 16) % DIM] += 1
    return v / (np.linalg.norm(v) or 1)


class EncTexteFactice:
    dim = DIM

    def encoder(self, textes):
        return np.stack([_sac_de_mots(t) for t in textes])


class EncImageFactice:
    dim = DIM

    def encoder_textes(self, textes):
        return np.stack([_sac_de_mots(t) for t in textes])

    def encoder_images(self, images):
        out = []
        for im in images:
            r, g, b = np.asarray(im.convert("RGB"), float).reshape(-1, 3).mean(0)
            v = np.zeros(DIM); v[:3] = (r, g, b); v[3:] = 1e-3
            out.append(v / np.linalg.norm(v))
        return np.stack(out)


def _png(couleur) -> bytes:
    buf = io.BytesIO(); Image.new("RGB", (64, 64), couleur).save(buf, format="PNG"); return buf.getvalue()


DOCS = {
    "manuel_pompe_a": dict(groupes=POMPES, famille="pompes",
                           texte="voyant orange clignotant pompe P-02 défaut d'amorçage manuel_pompe_a"),
    "proc_purge_separateur_b": dict(groupes=COMPS, famille="compresseurs",
                                    texte="purge du séparateur compresseur B vanne V-P1 proc_purge_separateur_b"),
    "plan_maintenance_preventive_compresseurs": dict(groupes=RESP, famille="compresseurs",
                                                     texte="plan de maintenance préventive budget compresseurs 2027"),
}
PHOTO_COMP = (240, 120, 10)     # couleur dominante de la « photo » du compresseur


@pytest.fixture(scope="module")
def systeme():
    client = QdrantClient(":memory:")
    creer_collections(client, "t", DIM, "i", DIM)
    depot = DepotMemoire()
    elements = []
    for did, d in DOCS.items():
        meta = {"titre": did, "groupe_acces": d["groupes"], "famille_equipement": d["famille"], "equipement_id": []}
        depot.enregistrer_document({"document_id": did, "groupe_acces": d["groupes"], "fichier": f"{did}.pdf"}, b"%PDF")
        depot.enregistrer_page(did, 1, _png((200, 200, 200)))
        elements.append(Element(f"{did}__p1__passage_1", did, 1, "passage", d["texte"], meta))
    meta_c = {"titre": "photo comp", "groupe_acces": COMPS, "famille_equipement": "compresseurs", "equipement_id": []}
    elements.append(Element("photo_panneau_comp_b__p1__photo", "photo_panneau_comp_b", 1, "photo",
                            "photo panneau compresseur B voyant orange", meta_c, image_png=_png(PHOTO_COMP)))
    depot.enregistrer_document({"document_id": "photo_panneau_comp_b", "groupe_acces": COMPS, "fichier": "p.jpg"}, b"jpg")
    meta_p = {"titre": "photo pompe", "groupe_acces": POMPES, "famille_equipement": "pompes", "equipement_id": []}
    elements.append(Element("photo_panneau_pompe_a__p1__photo", "photo_panneau_pompe_a", 1, "photo",
                            "photo panneau pompe A", meta_p, image_png=_png((90, 90, 200))))
    depot.enregistrer_document({"document_id": "photo_panneau_pompe_a", "groupe_acces": POMPES, "fichier": "q.jpg"}, b"jpg")
    for el in elements:
        depot.enregistrer_element(el)
    indexer(client, elements, EncTexteFactice(), EncImageFactice(), "t", "i")
    moteur = MoteurRecherche(client, EncTexteFactice(), EncImageFactice(), "t", "i")
    api = TestClient(creer_app(moteur, depot, config.UTILISATEURS_YAML))
    return moteur, depot, api, client


def _docs(resultats):
    return {r.document_id for r in resultats}


def test_question_ciblant_un_document_d_un_autre_groupe(systeme):
    moteur = systeme[0]
    q = "Comment faire la purge du séparateur du compresseur B ? proc_purge_separateur_b"
    # le responsable obtient bien le document : la question le cible
    assert "proc_purge_separateur_b" in _docs(moteur.rechercher(q, RESP, k=5))
    # le technicien pompes ne voit aucun document compresseurs, dans aucun mode
    for mode in ("texte", "fusion"):
        res = moteur.rechercher(q, ["techniciens_pompes"], mode=mode, k=10)
        assert "proc_purge_separateur_b" not in _docs(res)
        assert all("techniciens_pompes" in systeme[1].document(d)["groupe_acces"] for d in _docs(res))


def test_document_reserve_aux_responsables(systeme):
    moteur = systeme[0]
    q = "plan de maintenance préventive budget compresseurs 2027"
    assert "plan_maintenance_preventive_compresseurs" in _docs(moteur.rechercher(q, RESP, k=5))
    assert "plan_maintenance_preventive_compresseurs" not in _docs(moteur.rechercher(q, ["techniciens_compresseurs"], k=10))


def test_recherche_par_photo_filtree(systeme):
    moteur = systeme[0]
    photo = Image.new("RGB", (64, 64), PHOTO_COMP)      # photo identique à celle du compresseur B
    assert moteur.rechercher("", COMPS[:1], photo=photo, k=1)[0].document_id == "photo_panneau_comp_b"
    res = moteur.rechercher("", ["techniciens_pompes"], photo=photo, k=10)
    assert "photo_panneau_comp_b" not in _docs(res)


def test_filtre_applique_dans_chaque_requete_qdrant(systeme):
    moteur, client = systeme[0], systeme[3]
    appels = []
    original = client.query_points

    def espion(collection, **kw):
        appels.append(kw.get("query_filter"))
        return original(collection, **kw)

    client.query_points = espion
    try:
        moteur.rechercher("voyant orange", ["techniciens_pompes"], photo=Image.new("RGB", (8, 8)), mode="fusion")
    finally:
        client.query_points = original
    assert len(appels) == 3                                   # texte, texte->image, photo->image
    for f in appels:
        assert f is not None and f.must[0].key == "groupe_acces"
        assert f.must[0].match.any == ["techniciens_pompes"]


def test_api_ouverture_page_et_image_refusee(systeme):
    api, depot = systeme[2], systeme[1]
    h_pompes, h_comp = {"X-Utilisateur": "tech_pompes"}, {"X-Utilisateur": "tech_comp"}
    assert api.get("/documents/proc_purge_separateur_b/pages/1", headers=h_pompes).status_code == 403
    assert api.get("/documents/proc_purge_separateur_b/pages/1", headers=h_comp).status_code == 200
    assert api.get("/elements/photo_panneau_comp_b__p1__photo/image", headers=h_pompes).status_code == 403
    assert api.get("/elements/photo_panneau_comp_b__p1__photo/image", headers=h_comp).status_code == 200
    assert api.get("/documents/proc_purge_separateur_b/pages/1", headers={"X-Utilisateur": "inconnu"}).status_code == 401
    assert ("tech_pompes", "ouvrir_page", "proc_purge_separateur_b#p1", False) in depot.journal


def test_api_search_ne_renvoie_que_les_documents_autorises(systeme):
    api = systeme[2]
    r = api.post("/search", data={"question": "purge du séparateur compresseur B proc_purge_separateur_b", "k": 10},
                 headers={"X-Utilisateur": "tech_pompes"})
    assert r.status_code == 200
    assert all(x["document_id"] in ("manuel_pompe_a", "photo_panneau_pompe_a") for x in r.json()["resultats"])
