# MaintiDoc – Assistant documentaire multimodal pour la maintenance

Projet EMSI 2026, module « IA générative multimodale » · Équipe **NOMEQUIPE** (Abderrahman ERRITOUNI, Yassin EL HAMZAOUI).

Dépôt : https://github.com/ERRIABDO27/maintidoc · version rendue du livrable 2 : tag `v0.2-L2`.

**État : livrable 2 (RAG multimodal).** Le pipeline couvre l'ingestion des PDF (texte, tableaux, figures, OCR des
scans) et une double indexation dans Qdrant, avec BGE-M3 pour le texte et SigLIP 2 pour les images. La recherche
accepte une question avec ou sans photo, fusionne les listes par RRF pondérée et applique le filtrage par groupe
d'accès **avant** la recherche. L'API FastAPI et une page Streamlit l'exposent. Le corpus est synthétique (41
documents fictifs, voir `corpus/inventaire.csv`).

## 1. Prérequis

| Élément | Version testée |
|---|---|
| Python | 3.11.9 |
| Docker Desktop (Compose v2) | Qdrant 1.20.3, PostgreSQL 16, MinIO (image Chainguard figée par digest) |
| GPU (facultatif) | NVIDIA RTX 5070 Ti Laptop 12 Go, CUDA 12.8 ; sans GPU : `DEVICE=cpu`, voir `requirements.txt` |
| Espace disque | ≈ 6 Go (modèles Hugging Face + environnement) |

## 2. Installation

```powershell
git clone https://github.com/ERRIABDO27/maintidoc.git
cd maintidoc
git checkout v0.2-L2
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium      # seulement pour les captures d'écran et les rapports PDF
copy .env.example .env           # puis renseigner POSTGRES_PASSWORD, MINIO_ACCESS_KEY, MINIO_SECRET_KEY
docker compose up -d             # Qdrant :6333, PostgreSQL :5432, MinIO :9000 (console :9001)
```

`.env` n'est jamais versionné. `.env.example` liste les variables sans aucune valeur secrète. Au premier lancement,
les modèles sont téléchargés depuis Hugging Face : BGE-M3 ≈ 2,3 Go, SigLIP 2 ≈ 1,5 Go, plus les modèles EasyOCR.

## 3. Commandes

| Étape | Commande |
|---|---|
| (Re)générer le corpus synthétique (facultatif, déjà fourni) | `python scripts/generer_corpus.py` |
| Ingestion complète : extraction, OCR, découpage, index Qdrant, PostgreSQL, MinIO | `python scripts/ingest.py --corpus corpus/ --reinitialiser` |
| API (port 8000) | `uvicorn src.api.main:app --port 8000` |
| Page de test Streamlit (port 8501) | `streamlit run ui/app.py` |
| Tests du contrôle d'accès | `pytest tests/` |
| Photos de requête de l'évaluation | `python scripts/generer_photos_eval.py` |
| Évaluation : 2 configurations, Recall@5, MRR@10 | `python scripts/evaluer_recherche.py` |
| Benchmark OCR (EasyOCR vs RapidOCR) | `python scripts/benchmark_ocr.py` |
| Benchmark encodeurs d'images (CLIP multilingue vs SigLIP 2) | `python scripts/benchmark_encodeurs.py` |
| Captures d'écran (API et Streamlit lancés) | `python scripts/captures.py` |
| Archive de rendu | `python scripts/construire_livrables.py --equipe NOMEQUIPE --livrable 2` |

Sous Windows, si la console affiche des erreurs d'encodage, définissez `PYTHONUTF8=1` avant les commandes.

### Recherche par l'API

L'utilisateur fictif est transmis par l'en-tête `X-Utilisateur` (`tech_pompes`, `tech_comp` ou `resp_maint`, définis
dans `config/utilisateurs.yaml`).

```powershell
curl.exe -X POST http://localhost:8000/search -H "X-Utilisateur: tech_pompes" -F "question=Que signifie ce voyant ?" -F "mode=fusion" -F "k=5" -F "photo=@eval/photos/q_pompe_a_orange.jpg"
```

Chaque résultat contient `document_id`, `titre`, `page`, `type_element`, `extrait`, `score` (RRF) et `sources` (rang
dans chaque liste). Les modes sont `fusion` (texte + images) et `texte` (texte seul). Deux autres points d'entrée
contrôlent l'accès et renvoient 403 si le document est hors des groupes de l'utilisateur :

- `GET /elements/{element_id}/image` : miniature d'une figure ou d'une photo ;
- `GET /documents/{document_id}/pages/{page}` : rendu d'une page.

## 4. Modèles et outils

| Rôle | Modèle / outil | Version | Licence | Choix |
|---|---|---|---|---|
| Extraction PDF | PyMuPDF | 2.2 | AGPL-3.0 | imposé |
| OCR des PDF scannés | EasyOCR (fr + en, GPU) | 1.7.2 | Apache-2.0 | benchmark : CER ligne 14,6 % contre 24,0 % (RapidOCR) |
| Embeddings texte | `BAAI/bge-m3` (dense, 1024 dimensions, fp16) | sentence-transformers 6.3.0 | MIT | imposé |
| Encodeur texte-image | `google/siglip2-base-patch16-224` (768 dimensions) | transformers 5.25.1 | Apache-2.0 | benchmark : MRR@10 texte→image 0,76 contre 0,44 (CLIP multilingue ViT-B/32) |
| Base vectorielle | Qdrant (2 collections, cosinus, index de payload) | serveur 1.20.3, client 1.20.0 | Apache-2.0 | imposé |
| Métadonnées, journal | PostgreSQL | 16 | PostgreSQL | imposé |
| Fichiers (originaux, pages, figures) | MinIO | image Chainguard figée | AGPL-3.0 | imposé |
| API / interface | FastAPI / Streamlit | 0.165.1 / 1.68.0 | MIT / Apache-2.0 | imposé |

Le détail des benchmarks (qualité, temps, mémoire, licence) est dans `eval/benchmark_outils.csv`.

## 5. Temps d'indexation du corpus

Mesures de la dernière exécution de `scripts/ingest.py`, enregistrées dans `data/ingestion_stats.json`. Machine :
Core Ultra 9 285H, 31 Go de RAM, RTX 5070 Ti Laptop, modèles déjà en cache.

| Étape | Durée |
|---|---|
| Extraction, OCR (8 pages scannées) et rendu des pages | 88,4 s |
| Chargement des modèles | 11,2 s |
| Encodage et indexation Qdrant (217 points texte, 38 points image) | 2,2 s |
| **Total** | **106,9 s** |

Le corpus donne 41 documents et 217 éléments : 114 passages, 65 tableaux, 24 figures, 6 photos et 8 pages scannées.

## 6. Organisation du dépôt

```
config/utilisateurs.yaml     utilisateurs fictifs et groupes d'accès
corpus/                      documents, images, inventaire.csv, prompts_corpus.md
corpus_gen/                  générateur du corpus synthétique
src/ingestion/               extraction PyMuPDF, OCR, éléments et métadonnées
src/indexation/              encodeurs (BGE-M3, SigLIP 2, CLIP) et collections Qdrant
src/recherche/               recherche multimodale filtrée et fusion RRF pondérée
src/acces/                   contrôle d'accès (groupes, filtre Qdrant)
src/stockage/                PostgreSQL + MinIO
src/api/                     API FastAPI
ui/app.py                    page de test Streamlit
scripts/                     ingestion, évaluation, benchmarks, captures, livrables
tests/test_acces.py          6 tests du contrôle d'accès
eval/                        questions_test.csv, résultats, benchmarks, photos de requête, captures
docs/                        rapports, diagrammes, veille (veille_rag.md, sources_veille.csv)
```
