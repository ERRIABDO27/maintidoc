# MaintiDoc L1 + L2 — plan d'exécution

**Goal:** produire les livrables 1 (cadrage, corpus, architecture) et 2 (RAG multimodal) du projet MaintiDoc, depuis zéro, dans un dossier projet simple (sans Git ni GitHub, à la demande de l'utilisateur).

**Architecture:** corpus 100 % synthétique généré par script (cohérence des identifiants, codes d'alarme et pages) ; chaîne RAG Python : PyMuPDF + OCR → éléments (passages, tableaux, figures, pages) → BGE-M3 (texte) et encodeur CLIP multilingue (images) dans Qdrant, métadonnées dans PostgreSQL, fichiers dans MinIO ; recherche texte + image + photo fusionnée par RRF ; filtrage par groupe **avant** la recherche (filtre Qdrant) et contrôle à l'ouverture des pages/images ; FastAPI + Streamlit.

**Tech stack:** Python 3.11, PyTorch cu128 (RTX 5070 Ti 12 Go), reportlab/matplotlib/Pillow (génération), PyMuPDF, EasyOCR vs RapidOCR, sentence-transformers (BGE-M3, CLIP multilingue) vs SigLIP 2, Qdrant, PostgreSQL, MinIO, Docker Compose, FastAPI, Streamlit, pytest. Rapports : Markdown → HTML → PDF via Edge headless, diagrammes Mermaid.

**Spec:** `../../../L1_MaintiDoc_Consignes_du_livrable1.pdf`, `../../../L2_MaintiDoc_Consignes_du_livrable2.pdf`, cahier des charges global.

## Contraintes globales
- Rapports en français ; L1 10–15 pages, L2 8–12 pages, veille 3–4 pages (hors annexes).
- Corpus 30–50 documents, 2 familles (pompes centrifuges, compresseurs d'air) ; ≥10 docs visuels ; ≥2 PDF scannés ; ≥2 contradictoires ; ≥1 injection ; quelques docs en anglais signalés.
- `inventaire.csv` UTF-8, virgule, 20 colonnes exactes de la consigne ; fichiers nommés `<document_id>.<ext>` ; correspondance 1-pour-1 fichiers ↔ lignes.
- Nom d'équipe : `NOMEQUIPE` (placeholder, paramètre du script de construction des ZIP).
- Aucun secret : `.env.example` sans valeurs sensibles.

## Identifiants de référence (partagés par corpus, MCP, tests)
- Équipements : `POMPE-A-01` (Fluvex CP-50), `POMPE-B-02` (Fluvex CP-80), `COMP-A-01` (Pneumalis AV-15), `COMP-B-02` (Pneumalis AV-30).
- Groupes : `techniciens_pompes`, `techniciens_compresseurs`, `responsables`.
- Utilisateurs fictifs : `tech_pompes`, `tech_comp`, `resp_maint`.
- Codes : pompes `P-01`…`P-06`, compresseurs `C-01`…`C-06`.

## Review focus
1. Une question qui cible nommément un document d'un autre groupe → aucun résultat de ce document (tests d'accès).
2. Accès direct à une page/figure par URL sans droit → 403.
3. Photo de requête sans figure semblable autorisée → liste vide ou résultats texte seulement, pas d'erreur.
4. PDF scanné sans couche texte → texte OCR indexé avec sa page.
5. Inventaire modifié → réingestion idempotente (même `element_id`).

## Tâches
1. Squelette, dépendances figées (`requirements.txt` issu de `pip freeze` filtré).
2. `scripts/generer_corpus.py` : PDF texte, PDF scannés (rasterisés + bruit), photos de panneaux, photos de requête.
3. Inventaire généré à partir des PDF produits (pages, légendes de figures) + `prompts_corpus.md` + revue.
4. Rapport L1 + diagrammes Mermaid + README + ZIP L1.
5. `docker-compose.yml`, `src/ingestion`, `src/stockage`, `src/indexation`, `scripts/ingest.py`.
6. `src/recherche` (texte, image, photo, RRF), `src/acces`, `src/api`, `ui/app.py`, `tests/test_acces.py`.
7. `scripts/benchmark_ocr.py`, `scripts/benchmark_encodeurs.py`, `eval/questions_test.csv`, `scripts/evaluer_recherche.py` (Recall@5, MRR@10).
8. Veille (sources vérifiées), rapport L2, captures, ZIP L2.
