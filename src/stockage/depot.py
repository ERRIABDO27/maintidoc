"""Dépôt des métadonnées (PostgreSQL) et des fichiers (MinIO), avec une variante en mémoire pour les tests.

Clés MinIO : originaux/<fichier du corpus>, pages/<document_id>/p<page>.png, elements/<element_id>.png
"""
from __future__ import annotations

import io
import json
from datetime import datetime, timezone

from ..ingestion.elements import Element

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  document_id TEXT PRIMARY KEY, titre TEXT, version TEXT, famille TEXT, equipement_id TEXT[],
  type_document TEXT, nb_pages INT, langue TEXT, format TEXT, groupe_acces TEXT[], usage_test TEXT,
  fichier TEXT, inventaire JSONB);
CREATE TABLE IF NOT EXISTS elements (
  element_id TEXT PRIMARY KEY, document_id TEXT REFERENCES documents(document_id) ON DELETE CASCADE,
  page INT, type_element TEXT, numero TEXT, texte TEXT, image_key TEXT, source_ocr BOOLEAN);
CREATE TABLE IF NOT EXISTS journal_acces (
  id BIGSERIAL PRIMARY KEY, horodatage TIMESTAMPTZ, utilisateur TEXT, action TEXT, ressource TEXT, autorise BOOLEAN);
"""


def cle_page(document_id: str, page: int) -> str:
    return f"pages/{document_id}/p{page}.png"


class Depot:
    """Interface utilisée par l'ingestion et par l'API."""

    def initialiser(self, reinitialiser: bool = False): ...
    def enregistrer_document(self, doc: dict, original: bytes): ...
    def enregistrer_page(self, document_id: str, page: int, png: bytes): ...
    def enregistrer_element(self, el: Element): ...
    def document(self, document_id: str) -> dict | None: ...
    def element(self, element_id: str) -> dict | None: ...
    def lire_objet(self, cle: str) -> bytes | None: ...
    def journaliser(self, utilisateur: str, action: str, ressource: str, autorise: bool): ...


class DepotMemoire(Depot):
    def __init__(self):
        self.docs, self.els, self.objets, self.journal = {}, {}, {}, []

    def initialiser(self, reinitialiser=False):
        if reinitialiser:
            self.__init__()

    def enregistrer_document(self, doc, original):
        self.docs[doc["document_id"]] = dict(doc)
        self.objets[f"originaux/{doc['fichier']}"] = original

    def enregistrer_page(self, document_id, page, png):
        self.objets[cle_page(document_id, page)] = png

    def enregistrer_element(self, el):
        if el.image_png:
            el.image_key = f"elements/{el.element_id}.png"
            self.objets[el.image_key] = el.image_png
        self.els[el.element_id] = {"element_id": el.element_id, "document_id": el.document_id, "page": el.page,
                                   "type_element": el.type_element, "numero": el.numero, "texte": el.texte,
                                   "image_key": el.image_key, "source_ocr": el.source_ocr}

    def document(self, document_id):
        return self.docs.get(document_id)

    def element(self, element_id):
        return self.els.get(element_id)

    def lire_objet(self, cle):
        return self.objets.get(cle)

    def journaliser(self, utilisateur, action, ressource, autorise):
        self.journal.append((utilisateur, action, ressource, autorise))


class DepotPgMinio(Depot):
    def __init__(self, dsn: str, endpoint: str, access_key: str, secret_key: str, bucket: str):
        import psycopg
        from minio import Minio
        self.pg = psycopg.connect(dsn, autocommit=True)
        self.s3 = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=False)
        self.bucket = bucket

    def initialiser(self, reinitialiser=False):
        with self.pg.cursor() as c:
            if reinitialiser:
                c.execute("DROP TABLE IF EXISTS elements; DROP TABLE IF EXISTS documents;")
            c.execute(SCHEMA)
        if not self.s3.bucket_exists(self.bucket):
            self.s3.make_bucket(self.bucket)

    def _put(self, cle, data: bytes, ctype="image/png"):
        self.s3.put_object(self.bucket, cle, io.BytesIO(data), len(data), content_type=ctype)

    def enregistrer_document(self, doc, original):
        self._put(f"originaux/{doc['fichier']}", original,
                  "application/pdf" if doc["fichier"].endswith(".pdf") else "image/jpeg")
        with self.pg.cursor() as c:
            c.execute("""INSERT INTO documents VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                         ON CONFLICT (document_id) DO UPDATE SET titre=EXCLUDED.titre, version=EXCLUDED.version,
                         groupe_acces=EXCLUDED.groupe_acces, inventaire=EXCLUDED.inventaire, nb_pages=EXCLUDED.nb_pages""",
                      (doc["document_id"], doc["titre"], doc["version"], doc["famille_equipement"], doc["equipement_id"],
                       doc["type_document"], doc["nb_pages"], doc["langue"], doc["format"], doc["groupe_acces"],
                       doc["usage_test"], doc["fichier"], json.dumps(doc, ensure_ascii=False)))

    def enregistrer_page(self, document_id, page, png):
        self._put(cle_page(document_id, page), png)

    def enregistrer_element(self, el):
        if el.image_png:
            el.image_key = f"elements/{el.element_id}.png"
            self._put(el.image_key, el.image_png)
        with self.pg.cursor() as c:
            c.execute("""INSERT INTO elements VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (element_id) DO UPDATE
                         SET texte=EXCLUDED.texte, image_key=EXCLUDED.image_key, page=EXCLUDED.page""",
                      (el.element_id, el.document_id, el.page, el.type_element, el.numero, el.texte, el.image_key,
                       el.source_ocr))

    def _un(self, sql, arg):
        with self.pg.cursor() as c:
            c.execute(sql, (arg,))
            row = c.fetchone()
            return dict(zip([d.name for d in c.description], row)) if row else None

    def document(self, document_id):
        return self._un("SELECT * FROM documents WHERE document_id=%s", document_id)

    def element(self, element_id):
        return self._un("SELECT * FROM elements WHERE element_id=%s", element_id)

    def lire_objet(self, cle):
        try:
            r = self.s3.get_object(self.bucket, cle)
            try:
                return r.read()
            finally:
                r.close(); r.release_conn()
        except Exception:
            return None

    def journaliser(self, utilisateur, action, ressource, autorise):
        with self.pg.cursor() as c:
            c.execute("INSERT INTO journal_acces (horodatage, utilisateur, action, ressource, autorise) VALUES (%s,%s,%s,%s,%s)",
                      (datetime.now(timezone.utc), utilisateur, action, ressource, autorise))
