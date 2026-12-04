"""API FastAPI de MaintiDoc (livrable 2 : recherche multimodale et contrôle d'accès).

Identification de démonstration : en-tête « X-Utilisateur » contenant un identifiant de config/utilisateurs.yaml.
(L'authentification par jeton est prévue avec le workflow agentique.)

    uvicorn src.api.main:app --port 8000
"""
from __future__ import annotations

import io
from dataclasses import asdict
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image

from ..acces.controle import UtilisateurInconnu, autorise, groupes_de
from ..stockage.depot import Depot, cle_page

TAILLE_MAX_PHOTO = 8 * 1024 * 1024


def creer_app(moteur, depot: Depot, utilisateurs_yaml: Path) -> FastAPI:
    app = FastAPI(title="MaintiDoc API", version="0.2-L2")

    def utilisateur_courant(x_utilisateur: str = Header(...)) -> tuple[str, list[str]]:
        try:
            return x_utilisateur, groupes_de(x_utilisateur, utilisateurs_yaml)
        except UtilisateurInconnu:
            raise HTTPException(401, "utilisateur inconnu")

    def _verifier(user, document_id: str, action: str, ressource: str):
        doc = depot.document(document_id)
        ok = doc is not None and autorise(user[1], doc["groupe_acces"])
        depot.journaliser(user[0], action, ressource, ok)
        if doc is None:
            raise HTTPException(404, "document inconnu")
        if not ok:
            raise HTTPException(403, "accès refusé : document hors de vos groupes")

    @app.get("/health")
    def health():
        return {"statut": "ok"}

    @app.post("/search")
    async def search(question: str = Form(""), mode: str = Form("fusion"), k: int = Form(5),
                     photo: UploadFile | None = File(None), user=Depends(utilisateur_courant)):
        img = None
        if photo is not None and photo.filename:
            data = await photo.read()
            if len(data) > TAILLE_MAX_PHOTO:
                raise HTTPException(413, "photo trop volumineuse (8 Mo max.)")
            try:
                img = Image.open(io.BytesIO(data)).convert("RGB")
            except Exception:
                raise HTTPException(400, "photo illisible")
        if not question.strip() and img is None:
            raise HTTPException(400, "question ou photo requise")
        try:
            res = moteur.rechercher(question, user[1], photo=img, mode=mode, k=max(1, min(k, 20)))
        except ValueError as e:
            raise HTTPException(400, str(e))
        depot.journaliser(user[0], "search", question[:200], True)
        return {"utilisateur": user[0], "groupes": user[1], "mode": mode, "resultats": [asdict(r) for r in res]}

    @app.get("/elements/{element_id}/image")
    def image_element(element_id: str, user=Depends(utilisateur_courant)):
        el = depot.element(element_id)
        if el is None:
            raise HTTPException(404, "élément inconnu")
        _verifier(user, el["document_id"], "ouvrir_element", element_id)
        data = depot.lire_objet(el["image_key"]) if el["image_key"] else depot.lire_objet(cle_page(el["document_id"], el["page"]))
        if data is None:
            raise HTTPException(404, "image indisponible")
        return Response(data, media_type="image/png")

    @app.get("/documents/{document_id}/pages/{page}")
    def page_document(document_id: str, page: int, user=Depends(utilisateur_courant)):
        _verifier(user, document_id, "ouvrir_page", f"{document_id}#p{page}")
        data = depot.lire_objet(cle_page(document_id, page))
        if data is None:
            raise HTTPException(404, "page inconnue")
        return Response(data, media_type="image/png")

    return app


def _app_production() -> FastAPI:
    from qdrant_client import QdrantClient

    from .. import config
    from ..indexation.encodeurs import EncodeurTexte, creer_encodeur_image
    from ..recherche.moteur import MoteurRecherche
    from ..stockage.depot import DepotPgMinio

    moteur = MoteurRecherche(QdrantClient(url=config.QDRANT_URL), EncodeurTexte(config.EMBED_TEXTE, config.DEVICE),
                             creer_encodeur_image(config.ENCODEUR_IMAGE, config.DEVICE),
                             config.COLLECTION_TEXTE, config.COLLECTION_IMAGES)
    depot = DepotPgMinio(config.PG_DSN, config.MINIO_ENDPOINT, config.MINIO_ACCESS_KEY, config.MINIO_SECRET_KEY,
                         config.MINIO_BUCKET)
    return creer_app(moteur, depot, config.UTILISATEURS_YAML)


def __getattr__(nom):  # « uvicorn src.api.main:app » construit l'application à la demande
    if nom == "app":
        globals()["app"] = _app_production()
        return globals()["app"]
    raise AttributeError(nom)
