"""Création des collections Qdrant et indexation des éléments.

- Collection texte : passages, tableaux, légendes de figures, texte OCR et descriptions de photos (BGE-M3).
- Collection images : figures, photos et pages scannées (encodeur texte-image).
Les métadonnées sont stockées en charge utile, avec un index sur groupe_acces pour le filtrage.
"""
from __future__ import annotations

import io
import uuid

from PIL import Image
from qdrant_client import QdrantClient, models

from ..ingestion.elements import Element
from .encodeurs import EncodeurImage, EncodeurTexte

NS = uuid.UUID("6f1c3c3e-5b7a-4c1e-9d2a-6d61696e7469")   # espace de noms des identifiants de points


def point_id(element_id: str) -> str:
    """Identifiant déterministe : réindexer un élément remplace le point au lieu de le dupliquer."""
    return str(uuid.uuid5(NS, element_id))


def texte_a_indexer(el: Element) -> str:
    """En-tête contextuel (document, équipement, page, type) ajouté au contenu avant l'embedding."""
    eq = ", ".join(el.meta.get("equipement_id", []))
    return f"{el.meta.get('titre', '')} ({eq}) – page {el.page} – {el.type_element}\n{el.texte}"


def creer_collections(client: QdrantClient, col_texte: str, dim_texte: int, col_images: str, dim_images: int,
                      reinitialiser: bool = False):
    for nom, dim in ((col_texte, dim_texte), (col_images, dim_images)):
        if reinitialiser and client.collection_exists(nom):
            client.delete_collection(nom)
        if not client.collection_exists(nom):
            client.create_collection(nom, vectors_config=models.VectorParams(size=dim, distance=models.Distance.COSINE))
            for champ in ("groupe_acces", "document_id", "type_element", "famille_equipement"):
                client.create_payload_index(nom, champ, models.PayloadSchemaType.KEYWORD)


def indexer(client: QdrantClient, elements: list[Element], enc_texte: EncodeurTexte | None, enc_image: EncodeurImage | None,
            col_texte: str, col_images: str) -> tuple[int, int]:
    n_t = n_i = 0
    if enc_texte is not None:
        a_indexer = [e for e in elements if e.texte.strip()]
        for i in range(0, len(a_indexer), 64):
            lot = a_indexer[i:i + 64]
            vecs = enc_texte.encoder([texte_a_indexer(e) for e in lot])
            client.upsert(col_texte, [models.PointStruct(id=point_id(e.element_id), vector=v.tolist(), payload=e.payload())
                                      for e, v in zip(lot, vecs)])
            n_t += len(lot)
    if enc_image is not None:
        images = [e for e in elements if e.image_png and e.type_element in ("figure", "photo", "page")]
        for i in range(0, len(images), 32):
            lot = images[i:i + 32]
            vecs = enc_image.encoder_images([Image.open(io.BytesIO(e.image_png)) for e in lot])
            client.upsert(col_images, [models.PointStruct(id=point_id(e.element_id), vector=v.tolist(), payload=e.payload())
                                       for e, v in zip(lot, vecs)])
            n_i += len(lot)
    return n_t, n_i
