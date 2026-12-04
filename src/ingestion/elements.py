"""Modèle d'un élément recherchable et lecture des métadonnées depuis l'inventaire."""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, field
from pathlib import Path

TYPES = ("passage", "tableau", "figure", "page", "photo")


@dataclass
class Element:
    element_id: str            # <document_id>__p<page>__<type>_<n> : stable entre deux ingestions
    document_id: str
    page: int
    type_element: str          # passage | tableau | figure | page | photo
    texte: str                 # passage, tableau en Markdown, légende, texte OCR ou description de la photo
    meta: dict                 # métadonnées reprises de l'inventaire
    numero: str | None = None  # numéro de figure / tableau (« 8.1 »)
    source_ocr: bool = False
    image_png: bytes | None = field(default=None, repr=False)   # figure, page scannée ou photo (PNG)
    image_key: str | None = None                                # clé MinIO une fois stockée

    def payload(self) -> dict:
        """Charge utile Qdrant : tout ce qu'il faut pour filtrer et citer, sans l'image."""
        d = asdict(self)
        d.pop("image_png")
        d.pop("meta")
        d.update(self.meta)
        d["texte"] = self.texte[:1500]
        return d


def lire_inventaire(chemin: Path) -> dict[str, dict]:
    """Lit inventaire.csv ; découpe les champs multivalués (« a ; b ») en listes."""
    docs = {}
    with open(chemin, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            row["groupe_acces"] = [g.strip() for g in row["groupe_acces"].split(";") if g.strip()]
            row["equipement_id"] = [e.strip() for e in row["equipement_id"].split(";") if e.strip()]
            row["nb_pages"] = int(row["nb_pages"])
            docs[row["document_id"]] = row
    return docs


def meta_element(doc: dict) -> dict:
    """Sous-ensemble des colonnes de l'inventaire recopié dans chaque élément indexé."""
    return {k: doc[k] for k in ("titre", "version", "famille_equipement", "equipement_id", "type_document",
                                "groupe_acces", "langue", "format", "usage_test")}
