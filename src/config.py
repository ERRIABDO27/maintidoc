"""Configuration centralisée, lue depuis l'environnement (.env) avec des valeurs par défaut locales."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
PG_DSN = (f"host={os.getenv('POSTGRES_HOST', 'localhost')} port={os.getenv('POSTGRES_PORT', '5432')} "
          f"dbname={os.getenv('POSTGRES_DB', 'maintidoc')} user={os.getenv('POSTGRES_USER', 'maintidoc')} "
          f"password={os.getenv('POSTGRES_PASSWORD', '')}")
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "localhost:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "maintidoc")

EMBED_TEXTE = os.getenv("EMBED_TEXTE", "BAAI/bge-m3")
ENCODEUR_IMAGE = os.getenv("ENCODEUR_IMAGE", "google/siglip2-base-patch16-224")
OCR_MOTEUR = os.getenv("OCR_MOTEUR", "easyocr")
DEVICE = os.getenv("DEVICE", "cuda")

COLLECTION_TEXTE = "maintidoc_texte"
COLLECTION_IMAGES = "maintidoc_images"
UTILISATEURS_YAML = ROOT / "config" / "utilisateurs.yaml"
CORPUS = ROOT / "corpus"
