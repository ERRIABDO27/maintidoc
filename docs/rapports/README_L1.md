# MaintiDoc – Livrable 1 (cadrage, corpus et architecture)

**Équipe :** NOMEQUIPE
**Membres :** Abderrahman ERRITOUNI (R2 – RAG et modèles) · Yassin EL HAMZAOUI (R1 – données et qualité, R3 – agent, sécurité et interface)
**Module :** IA générative multimodale – EMSI 2026

## Objectif du projet

MaintiDoc est un assistant documentaire multimodal et agentique pour les techniciens de maintenance. Il répond à
une question, accompagnée ou non d'une photo de panneau, en citant la page et la figure des documents que
l'utilisateur a le droit de consulter. Il consulte l'historique d'un équipement via un outil MCP et prépare des
tickets, qu'il ne crée qu'après une approbation humaine. Le livrable 1 fixe le cadre, le corpus, l'architecture
cible et les risques.

## Contenu du ZIP

| Élément | Contenu |
|---|---|
| `L1_MaintiDoc_NOMEQUIPE_Rapport.pdf` | Rapport complet : cadrage, corpus, architecture, flux, risques, planning |
| `L1_MaintiDoc_NOMEQUIPE_LienGitHub.txt` | URL du dépôt GitHub de l'équipe : https://github.com/ERRIABDO27/maintidoc |
| `README.md` | Ce fichier |
| `L1_MaintiDoc_NOMEQUIPE_Corpus/` | `inventaire.csv` (41 documents), `prompts_corpus.md`, `documents/famille_1/` (pompes), `documents/famille_2/` (compresseurs), `images/` (photos) |

## Le corpus en bref

- 41 documents synthétiques couvrant deux familles d'équipements : pompes centrifuges Fluvex CP-50/CP-80
  (POMPE-A-01, POMPE-B-02) et compresseurs à vis Pneumalis AV-15/AV-30 (COMP-A-01, COMP-B-02).
- 39 documents avec éléments visuels, 3 PDF scannés (sans couche texte), 2 paires de documents contradictoires,
  1 document piégé (injection de prompt), 2 documents en anglais et 6 photos.
- Fichiers nommés `<document_id>.<extension>` ; correspondance 1-pour-1 avec `inventaire.csv`.

## Structure du dépôt

Dépôt GitHub (public) : https://github.com/ERRIABDO27/maintidoc

```
maintidoc/
├── corpus/            inventaire.csv, prompts_corpus.md, documents/famille_1|2/, images/
├── corpus_gen/        référentiel et générateurs du corpus (reproductible)
├── docs/diagrammes/   sources Mermaid des schémas du rapport
├── docs/rapports/     sources Markdown des rapports
└── scripts/           generer_corpus.py, construire_rapport.py, construire_livrables.py
```

Pour régénérer le corpus : `python scripts/generer_corpus.py`
