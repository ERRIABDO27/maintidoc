<div class="cover" markdown="1">

# MaintiDoc – Livrable 2

<p class="sub">RAG multimodal : ingestion, recherche et contrôle d'accès<br/>Assistant documentaire multimodal et agentique pour la maintenance</p>

| | |
|---|---|
| Module | IA générative multimodale – EMSI 2026 |
| Enseignante | Pr. Mariam CHERRABI |
| Équipe | NOMEQUIPE |
| Membres | Abderrahman ERRITOUNI · Yassin EL HAMZAOUI |
| Livrable | 2 sur 6 – semaine 2 |
| Date | décembre 2026 |

</div>

<div class="pb"></div>

# Sommaire

1. Architecture et écarts par rapport au livrable 1
2. Résumé de la veille
3. Choix d'ingestion
4. Indexation, recherche et benchmarkings
5. Contrôle d'accès
6. Résultats de l'évaluation
7. Captures d'écran
8. Difficultés rencontrées et répartition du travail

**En bref.** Les 41 documents du corpus donnent 217 éléments recherchables : passages, tableaux, figures, photos et
pages scannées. Ils sont indexés en 106,9 s dans Qdrant : 217 vecteurs texte BGE-M3 et 38 vecteurs image SigLIP 2.
Une question, avec ou sans photo, interroge trois listes (texte, texte→image, photo→image) toutes filtrées par
groupe d'accès, puis les fusionne par RRF pondérée. Sur 19 questions de recherche, la recherche texte seule obtient un
**Recall@5 de 1,00** (MRR@10 0,79) et la fusion texte + images **0,89** (MRR@10 0,59). L'écart est analysé en section
6. Les 6 tests d'accès passent, et aucun document interdit n'est apparu sur les 60 recherches de l'évaluation.

# 1. Architecture et écarts par rapport au livrable 1

La chaîne réalisée suit l'architecture cible du L1 pour les blocs Ingestion, Recherche documentaire, Stockage, API et
Interface (figure 1). Les blocs Orchestrateur, VLM, MCP et Approbation sont prévus pour les semaines 3 et 4.

| Écart par rapport au L1 | Justification |
|---|---|
| Encodeur texte-image : SigLIP 2 base au lieu de CLIP multilingue ViT-B/32 (« à préciser » au L1) | Benchmark : MRR@10 texte FR→image 0,76 contre 0,44, pour +3 ms par image et +0,4 Go de GPU (section 4.3) |
| OCR : EasyOCR (« OCR local à préciser » au L1) | Benchmark : CER ligne 14,6 % contre 24,0 % ; 88 % des mots retrouvés contre 33 % (section 4.3) |
| Recherche codée directement avec `qdrant-client`, sans LangChain | Le filtre d'accès est explicite dans chaque appel et vérifiable par test ; LangChain/LangGraph arrivera avec l'agent (S4) |
| Fusion RRF **pondérée** au lieu d'une RRF simple | À poids égaux, les listes visuelles évinçaient les tableaux pertinents (Recall@5 0,79 contre 0,89) |
| Pas de reranker | Hors périmètre du L2 d'après les consignes ; prévu en S5 comme au planning du L1 |
| Identification par en-tête `X-Utilisateur` au lieu d'un jeton | Suffisant pour démontrer le filtrage ; l'authentification par jeton est reportée avec l'approbation (S4) |
| Découpage structurel, passages de 900 caractères (le L1 proposait « par page et par tableau ») | Une page de manuel mêle plusieurs sujets ; voir la section 3 et la fiche 1 de la veille |
| Infrastructure : Qdrant 1.20.3, image MinIO Chainguard figée par digest | Client 1.20 incompatible avec le serveur 1.13 ; l'image `minio/minio` n'est plus publiée sur Docker Hub |

```mermaid
%% nom: chaine_recherche_l2
flowchart TB
  API["FastAPI POST /search<br/>(utilisateur : en-tête X-Utilisateur)"]
  API -->|"groupes"| F["Filtre Qdrant<br/>groupe_acces ∈ groupes"]
  API --> T["BGE-M3<br/>question → 1024 d"]
  API --> S1["SigLIP 2 texte<br/>question → 768 d"]
  API --> S2["SigLIP 2 image<br/>photo → 768 d"]
  T --> QT[("Qdrant<br/>maintidoc_texte")]
  S1 --> QI[("Qdrant<br/>maintidoc_images")]
  S2 --> QI
  F -.-> QT
  F -.-> QI
  QT -->|"top 20"| R["RRF pondérée (k = 60, poids 1 / 0,5 / 0,5)<br/>→ top 5 : document, page, type, extrait / miniature, score"]
  QI -->|"2 × top 20"| R
  R -->|"miniatures et pages : contrôle 403"| M[("MinIO + PostgreSQL")]
```

<p class="cap">Figure 1 – Chaîne de recherche du livrable 2 (le filtre d'accès accompagne chacune des trois requêtes)</p>

`inventaire.csv` est **inchangé** depuis le livrable 1 (fichier identique à celui du ZIP L1).

# 2. Résumé de la veille

La veille (document séparé, 4 pages, 9 sources dont 7 primaires) a servi à justifier nos choix, pas à résumer la
littérature. **Appliquées** dans le code du L2 :

- découpage selon la structure (tableaux et figures isolés, passages de 900 caractères avec un bloc de recouvrement) [S3] ;
- préfixe de contexte « titre (équipement) – page – type » avant l'embedding, version déterministe de la *contextual
  retrieval* [S3][S4] ;
- filtrage par métadonnées dans la requête vectorielle, avec index de payload (`MatchAny`) [S1] ;
- fusion RRF pondérée, telle que documentée par Qdrant [S2] ;
- encodeur multilingue récent SigLIP 2 [S6].

**Reportées** : recherche hybride dense + mots-clés pour les codes d'alarme (S5) [S2][S5], reclassement (S5) [S4],
évaluation des réponses avec RAGAS (S5) [S8], et défenses contre l'injection indirecte au moment de la génération
(S3) [S9]. **Écartée** : la recherche directe sur l'image de page (ColPali) [S7], trop coûteuse en vecteurs et en GPU
pour 8 pages scannées.

# 3. Choix d'ingestion

`python scripts/ingest.py --corpus corpus/` relance toute la chaîne. Le script lit `inventaire.csv`, vérifie que
chaque fichier existe, extrait les éléments, enregistre originaux et rendus dans MinIO et les métadonnées dans
PostgreSQL, puis indexe dans Qdrant. Le traitement dépend du format déclaré dans l'inventaire.

| Format (inventaire) | Traitement | Éléments produits |
|---|---|---|
| `pdf_texte` (30 documents) | PyMuPDF : `find_tables` → tableau Markdown avec sa légende ; images de figure découpées à 150 dpi avec leur légende ; blocs de texte restants regroupés en passages ; marges d'en-tête et de pied (50 pt) exclues | passages, tableaux, figures |
| `pdf_scanne` (3 documents, 8 pages) | Rendu de la page à 200 dpi → EasyOCR (fr + en, confiance > 0,2), lignes remises dans l'ordre de lecture, mêmes marges exclues → même découpage | passages (`source_ocr = true`) + 1 élément `page` (image de la page) |
| `jpg` (6 photos) | Miniature de 1280 px ; texte = titre + éléments visuels déclarés dans l'inventaire + équipement | 1 élément `photo` |

**Taille des passages : 900 caractères**, découpés aux frontières de blocs, avec un bloc de recouvrement. Une étape
de procédure du corpus fait 300 à 700 caractères avec ses valeurs (couple, quantité, périodicité). Au-delà d'environ
1 000 caractères, un passage mélange deux sections : par exemple « Mise en service » et « Panneau de commande ». La
valeur de 900 garde une étape entière et reste proche des 600 caractères avec 10-15 % de recouvrement cités par [S3].
Tableaux et figures ne sont jamais coupés : un tableau de codes d'alarme reste un seul élément. Avant l'embedding,
chaque élément est préfixé par son contexte, par exemple « Procédure de vidange du palier pompe A (v2) (POMPE-A-01)
– page 3 – tableau ».

**Bilan de l'ingestion.** 217 éléments : 114 passages, 65 tableaux, 24 figures, 6 photos et 8 pages scannées.
MinIO conserve l'original de chaque document (`originaux/`), le rendu de chaque page (`pages/<doc>/p<n>.png`) et
chaque figure (`elements/<id>.png`). Chaque figure garde ainsi un lien vers sa page d'origine pour le VLM de la
semaine 3. PostgreSQL contient les tables `documents`, `elements` et `journal_acces`.

**Exemple d'élément indexé** : charge utile Qdrant de `proc_vidange_a_v2__p3__tableau_3_1`, vecteur BGE-M3 de 1024
dimensions, identifiant de point uuid5 déterministe.

```json
{ "element_id": "proc_vidange_a_v2__p3__tableau_3_1", "document_id": "proc_vidange_a_v2", "page": 3,
  "type_element": "tableau", "numero": "3.1", "source_ocr": false, "image_key": null,
  "texte": "Tableau 3.1 – Valeurs de référence (v2)\n| Paramètre | Valeur |\n|---|---|\n| Couple de serrage bouchon | 35 N·m | …",
  "titre": "Procédure de vidange du palier pompe A (v2)", "version": "v2 (2025-02)",
  "famille_equipement": "pompes", "equipement_id": ["POMPE-A-01"], "type_document": "procedure",
  "groupe_acces": ["techniciens_pompes", "responsables"], "langue": "fr", "format": "pdf_texte",
  "usage_test": "contradictoire" }
```

L'élément image correspondant à une figure, par exemple `manuel_pompe_a__p8__figure_8_1`, porte la même charge
utile, avec `image_key = elements/manuel_pompe_a__p8__figure_8_1.png` et un vecteur SigLIP 2 de 768 dimensions.

# 4. Indexation, recherche et benchmarkings

## 4.1 Index

| Collection Qdrant | Contenu | Modèle | Dimension | Points |
|---|---|---|---|---|
| `maintidoc_texte` | tous les éléments (texte, tableau Markdown, légende, texte OCR, description de photo) | `BAAI/bge-m3` (fp16) | 1024 | 217 |
| `maintidoc_images` | figures, photos et pages scannées (image) | `google/siglip2-base-patch16-224` | 768 | 38 |

Les deux collections utilisent la distance cosinus. Des index de payload portent sur `groupe_acces`, `document_id`,
`type_element` et `famille_equipement`. Le corpus s'indexe en 106,9 s : 88,4 s d'extraction et d'OCR, 11,2 s de
chargement des modèles et 2,2 s d'encodage. Ces temps sont reportés dans le README.

## 4.2 Recherche et fusion

Pour une question, `MoteurRecherche.rechercher()` exécute jusqu'à trois requêtes Qdrant de 20 candidats chacune.
Chacune porte le filtre `groupe_acces ∈ groupes de l'utilisateur` :

- **texte** : la question encodée par BGE-M3 dans `maintidoc_texte` ;
- **texte→image** : la question encodée par l'encodeur de texte de SigLIP 2 dans `maintidoc_images`, pour qu'une
  question en français retrouve une figure ;
- **photo→image**, si une photo est jointe : la photo encodée par SigLIP 2, pour trouver les figures et photos
  similaires.

Les listes sont fusionnées par RRF pondérée : score(e) = Σᵢ wᵢ / (60 + rangᵢ(e)), avec w = 1 pour le texte et 0,5
pour chaque liste visuelle. Les 5 premiers résultats sont restitués avec document, titre, page, type, extrait
(400 caractères), score RRF, rang dans chaque liste et clé de la miniature. L'API (`POST /search`) et la page
Streamlit les affichent avec la miniature servie par `GET /elements/{id}/image`. Le mode `texte` (BGE-M3 seul) sert de
configuration de référence.

## 4.3 Benchmarkings

Les deux benchmarks sont reproductibles par script, sur la même machine (RTX 5070 Ti Laptop 12 Go). Les résultats
complets sont dans `eval/benchmark_outils.csv` et dans les fichiers JSON de `eval/`.

**OCR**, sur les 8 pages des 3 PDF scannés, avec une vérité terrain exacte : le texte des pages avant numérisation
simulée. Le CER strict sur la page entière pénalise surtout l'ordre de lecture et les étiquettes des graphiques, qui
sont absentes de la vérité terrain. Nous avons donc retenu comme critère le **CER ligne** : chaque ligne de référence
est comparée à la ligne OCR la plus proche.

| Outil | CER ligne (strict) | Mots retrouvés | Valeurs numériques | Temps / page | Mémoire | Licence | Décision |
|---|---|---|---|---|---|---|---|
| EasyOCR 1.7.2 (GPU) | **14,6 %** (44 %) | **88 %** | **99 %** | **1,14 s** | RAM +759 Mo, GPU 4,0 Go | Apache-2.0 | **Retenu** |
| RapidOCR 1.4.4 (ONNX, CPU) | 24,0 % (51 %) | 33 % | 93 % | 3,57 s | RAM +71 Mo | Apache-2.0 | Écarté (option `OCR_MOTEUR`) |

Le faible rappel lexical de RapidOCR vient de ses modèles PP-OCR par défaut, qui collent les mots latins entre eux
(« Arrêteretconsigner »). Cela pénalise directement la recherche. EasyOCR occupe plus de mémoire GPU, mais seulement
pendant l'ingestion.

**Encodeurs texte-image**, testés sur les 38 éléments visuels réellement indexés. Deux tâches : 13 descriptions en
français avec leurs figures attendues, et les 7 photos de requête, qui sont de nouvelles prises de vue des équipements
avec une autre perspective, un autre éclairage et un autre cadrage.

| Encodeur | Texte FR → image : Succès@5 / MRR@10 | Photo → image : Succès@5 / MRR@10 | Temps | GPU (pic) | Licence | Décision |
|---|---|---|---|---|---|---|
| SigLIP 2 base patch16-224 | **85 % / 0,76** | 100 % / **1,00** | 9,5 ms/image ; 6,6 ms/requête | 1,56 Go | Apache-2.0 | **Retenu** |
| CLIP multilingue ViT-B/32 | 54 % / 0,44 | 100 % / 0,91 | 6,9 ms/image ; 7,0 ms/requête | 1,16 Go | Apache-2.0 (texte) ; MIT (image) | Écarté |

Les deux modèles reconnaissent bien une photo du même équipement. La différence porte sur les questions en français :
CLIP multilingue place la photo du séparateur en tête de 7 requêtes sur 13, quelle que soit la description, alors
qu'elle n'est attendue que pour une seule. SigLIP 2 classe correctement panneaux, courbes, circuits air-huile et
courbes de tendance. Les deux modèles restent faibles sur les schémas électriques et hydrauliques : ce point reste à
surveiller. Le surcoût de SigLIP 2 (environ 3 ms par image, 0,4 Go) est négligeable pour 38 images.

# 5. Contrôle d'accès

**Principe.** Trois utilisateurs fictifs sont définis dans `config/utilisateurs.yaml` :

| Utilisateur | Groupes | Documents accessibles |
|---|---|---|
| `tech_pompes` | `techniciens_pompes` | 20 |
| `tech_comp` | `techniciens_compresseurs` | 19 |
| `resp_maint` | `responsables` | 41 |

Les groupes d'un document viennent de la colonne `groupe_acces` de l'inventaire et sont copiés dans chaque point
Qdrant. Le filtre `MatchAny(groupe_acces, groupes de l'utilisateur)` est construit une seule fois par recherche et
passé à **chacune** des requêtes Qdrant. Le calcul de similarité ne porte donc que sur les éléments autorisés : aucun
résultat interdit n'est retiré après coup. Une liste de groupes vide devient une valeur impossible, ce qui renvoie
zéro résultat au lieu de tout renvoyer. À l'ouverture, `GET /documents/{id}/pages/{n}` et
`GET /elements/{id}/image` vérifient à nouveau les groupes du document dans PostgreSQL : ils renvoient 403 en cas de
refus, 401 pour un utilisateur inconnu, et journalisent chaque tentative dans `journal_acces`.

**Tests automatiques** (`pytest tests/` : **6 passés**). Ils tournent sur un Qdrant en mémoire avec des encodeurs
factices déterministes, pour tester la logique de filtrage indépendamment des modèles :

| Test | Ce qui est démontré |
|---|---|
| `test_question_ciblant_un_document_d_un_autre_groupe` | La question cite `proc_purge_separateur_b` : le responsable l'obtient, le technicien pompes jamais, en mode texte comme en fusion |
| `test_document_reserve_aux_responsables` | Le plan de maintenance des compresseurs n'est jamais renvoyé au technicien compresseurs |
| `test_recherche_par_photo_filtree` | Une photo identique à celle du compresseur B ne fait pas sortir cette photo pour le technicien pompes |
| `test_filtre_applique_dans_chaque_requete_qdrant` | Un espion vérifie que les 3 appels Qdrant portent le filtre sur les groupes de l'utilisateur |
| `test_api_ouverture_page_et_image_refusee` | Page et miniature : 403 pour l'autre groupe, 200 pour le bon, 401 pour un inconnu, refus journalisé |
| `test_api_search_ne_renvoie_que_les_documents_autorises` | `POST /search` ne renvoie que des documents du groupe de l'utilisateur |

Sur le vrai système, l'évaluation vérifie aussi l'accès pour chaque question et chaque configuration : 60/60
recherches sans document interdit. Elle comprend un cas d'accès explicite, Q12 : `tech_pompes` demande la purge du
séparateur du compresseur B, et aucun document compresseur n'apparaît.

# 6. Résultats de l'évaluation

**Jeu de test** (`eval/questions_test.csv`) : 20 questions rédigées par l'équipe, dont 7 avec photo, 3 contradictoires
(versions v1/v2), 2 ambiguës (voyant orange pompe ou compresseur, dont une avec photo) et 1 cas d'accès refusé. Les
éléments attendus sont donnés au niveau (document_id, page). Un résultat compte comme bon si son couple (document,
page) est attendu : une figure ou un tableau de la bonne page compte. Les photos du corpus ne sont pas des éléments
attendus, car elles ne contiennent pas la réponse documentaire.

| Q | Type | Photo | Texte seul : attendu dans le top 5 / rang | Texte + images : attendu dans le top 5 / rang |
|---|---|---|---|---|
| Q01 | texte | – | oui / 1 | oui / 5 |
| Q02 | contradictoire | – | oui / 5 | **non** / 7 |
| Q03 | contradictoire | – | oui / 3 | **non** / 6 |
| Q04 | contradictoire | – | oui / 2 | oui / 2 |
| Q05 | texte | – | oui / 1 | oui / 1 |
| Q06 | texte | – | oui / 1 | oui / 2 |
| Q07 | visuel | – | oui / 1 | oui / 1 |
| Q08 | visuel | – | oui / 2 | oui / **1** |
| Q09 | texte scanné | – | oui / 1 | oui / 1 |
| Q10 | ambigu | – | oui / 1 | oui / 2 |
| Q11 | visuel | – | oui / 1 | oui / 1 |
| Q12 | accès refusé | – | aucun document interdit | aucun document interdit |
| Q13 | texte anglais | – | oui / 1 | oui / 4 |
| Q14 | photo | oui | oui / 2 | oui / 5 |
| Q15 | photo | oui | oui / 1 | oui / 3 |
| Q16 | photo | oui | oui / 2 | oui / 5 |
| Q17 | photo | oui | oui / 2 | oui / **1** |
| Q18 | photo | oui | oui / 1 | oui / 1 |
| Q19 | photo ambiguë | oui | oui / 1 | oui / 4 |
| Q20 | photo | oui | oui / 1 | oui / 1 |

**Métriques (bonus)**, calculées par `scripts/evaluer_recherche.py` sur les 19 questions de recherche, selon les
définitions des consignes :

| Configuration | Recall@5 | MRR@10 | Recall@5 avec photo (7) | MRR@10 avec photo | Temps moyen |
|---|---|---|---|---|---|
| Texte seul (BGE-M3) | **1,000** | **0,791** | 1,000 | 0,786 | 28 ms |
| Texte + images, RRF pondérée (retenue) | 0,895 | 0,592 | 1,000 | 0,569 | 61 ms |
| Texte + images, RRF à poids égaux (ablation) | 0,789 | 0,461 | 0,714 | 0,247 | 56 ms |

**Lecture.** Sur ce jeu, les listes visuelles **dégradent** le classement. La fusion ne gagne que sur les questions
dont la réponse est une figure : Q08 (courbe hauteur-débit) et Q17 (réservoir séparateur) remontent au rang 1. Deux
causes générales expliquent ce résultat. D'abord, l'encodeur de texte de SigLIP 2 rapproche les questions des
**pages scannées**, qui sont des images de texte, et ajoute un second vote aux procédures v1 obsolètes. Ensuite, la
recherche photo→image trouve très bien les **photos du corpus**, mais ces photos ne contiennent pas la réponse. La
pondération à 0,5 corrige déjà une partie de l'écart : le Recall@5 passe de 0,79 à 0,89. Nous gardons la fusion
pondérée comme mode par défaut, parce qu'elle fait remonter figures et photos pour le VLM de la semaine 3. Les poids
n'ont pas été optimisés sur ce jeu de 20 questions, pour éviter le sur-ajustement.

**Analyse de 3 échecs** (configuration texte + images) :

| | Q02 – contradictoire (`tech_pompes`) | Q14 – photo (`tech_pompes`) | Q19 – photo ambiguë (`resp_maint`) |
|---|---|---|---|
| Question | « Quel est le couple de serrage du bouchon de vidange du palier de la pompe CP-50 ? » ; attendu : `proc_vidange_a_v2` p.3 (35 N·m) | « Que signifie ce voyant ? » + photo du panneau de la pompe A (V2 orange, afficheur P-02) ; attendu : `manuel_pompe_a` p.8/9, `codes_alarme_pompes` p.1/2 | « Voyant orange clignotant : de quoi s'agit-il ? » + gros plan flou, sans marque ni afficheur ; attendu : pages « voyants » des deux familles |
| Résultat obtenu | 1. `proc_vidange_a_v1` p.1 (page scannée) ; 2. v1 p.2 (page) ; 3. v2 p.2 (figure) ; 4-5. manuels p.10. Attendu au **rang 7** (rang 5 en texte seul) | 1. `proc_vidange_a_v2` p.2 (figure) ; 2-3. photos des panneaux A et B ; 4. `manuel_pompe_b` p.8 ; 5. `manuel_pompe_a` p.8. Attendu au rang 5, après le manuel de la **mauvaise pompe** | 1-3. photos des panneaux compresseur A, compresseur B, pompe A ; 4. `codes_alarme_compresseurs` p.2. Attendu au rang 4 (rang 1 en texte seul) |
| Cause probable | Les deux versions sont indexées sans notion de version en vigueur. Les pages scannées de la v1 reçoivent un vote supplémentaire de la liste texte→image, alors que le tableau de la v2 n'est trouvé que par la liste texte | La question ne nomme pas l'équipement : la liste texte place le manuel CP-80 avant le CP-50 (panneaux identiques). La photo identifie bien la pompe A (photo du corpus au rang 1 de la liste photo), mais cette information n'est pas réutilisée | Les photos du corpus occupent le haut du classement. Le gros plan ressemble davantage aux photos de compresseur : la fusion « tranche » une ambiguïté que la recherche ne peut pas lever |
| Piste de correction | Ajouter à l'inventaire un statut de version (`en_vigueur` / `remplacee`) et pénaliser ou filtrer les versions remplacées. Ne pas interroger les pages scannées par texte→image (le texte OCR suffit). En S3, le VLM signale la contradiction en citant les deux versions | Exploiter la photo pour **identifier l'équipement** (champ `equipement_id` de la photo trouvée), puis privilégier les éléments de cet équipement dans la liste texte. En S3, le VLM lit l'afficheur « P-02 » | Limiter à une photo du corpus dans le top 5 et garder les deux familles quand l'équipement est inconnu. En S4, l'agent pose une question de clarification (cas d'usage prévu au L1) |

Un essai exploratoire des deux corrections les plus simples, non intégré au code du L2, donne une première mesure.
Retirer les pages scannées des listes visuelles et garder au plus une photo dans le top 5 porte la fusion à Recall@5
**0,947** et MRR@10 **0,618**. Q19 remonte au rang 2 et Q13 au rang 2, mais Q02 reste au rang 6. Le statut de version
est donc nécessaire, et ces corrections seront validées sur le jeu complet en semaine 5.

# 7. Captures d'écran

Les trois captures ont été produites par `scripts/captures.py` (Playwright sur la page Streamlit). Les fichiers
complets sont dans `Resultats/captures/` ; des extraits sont reproduits ci-dessous.

![Recherche texte](img/recherche_texte_extrait.png)

<p class="cap">Figure 2 – Recherche texte (<code>tech_comp</code>) : « Comment purger le séparateur du compresseur B ? ». La figure du réservoir SEP-30 (rang 1, rang 1 dans la liste texte→image) et la photo du séparateur précèdent les passages de la procédure C-PUR.</p>

![Recherche avec photo](img/recherche_photo_extrait.png)

<p class="cap">Figure 3 – Recherche avec photo (<code>tech_pompes</code>) : photo du panneau de la pompe A avec V2 orange. La photo du corpus est trouvée (rang 1 de la liste photo), mais le tableau des voyants du manuel CP-50 n'arrive qu'en 5ᵉ position : c'est l'échec Q14 analysé en section 6.</p>

![Accès refusé](img/acces_refuse_extrait.png)

<p class="cap">Figure 4 – Accès refusé (<code>tech_pompes</code>) : la recherche « purge du séparateur du compresseur B » ne renvoie que des documents pompes, et l'ouverture de <code>proc_purge_separateur_b</code> p.1 est refusée (HTTP 403, tentative journalisée).</p>

# 8. Difficultés rencontrées et répartition du travail

**Difficultés et solutions.**

| Difficulté | Solution |
|---|---|
| Client Qdrant 1.20 refusé par le serveur 1.13 | Serveur passé en 1.20.3, version figée dans `docker-compose.yml` |
| Image `minio/minio` retirée de Docker Hub ; quay.io refuse l'accès anonyme | Image MinIO Chainguard figée par digest |
| EasyOCR plante sur la console Windows (cp1252) | Exécution en UTF-8 (`PYTHONUTF8=1`), documentée dans le README |
| CER strict de 44 % alors que l'OCR lit bien | Analyse des sorties : ordre de lecture et étiquettes de graphiques ; ajout du CER ligne et du rappel lexical |
| La fusion à poids égaux dégradait la recherche | RRF pondérée, ablation conservée dans l'évaluation, causes analysées (section 6) |
| Captures Streamlit tronquées (défilement interne, rendu en cours) | Attente de la fin d'exécution du script, fenêtre haute puis rognage automatique |
| Encodeur d'images changé après le benchmark | Réindexation complète en 107 s grâce au script d'ingestion unique |

**Répartition du travail.** Elle suit les rôles définis au L1.

| Membre | Rôle | Travaux du L2 |
|---|---|---|
| Abderrahman ERRITOUNI | R2 – RAG et modèles | Ingestion PyMuPDF et découpage, encodeurs et index Qdrant, recherche multimodale et RRF, benchmark des encodeurs, rapport (sections 3-4) |
| Yassin EL HAMZAOUI | R1 + R3 – Données, qualité, sécurité, interface | OCR et benchmark OCR, jeu de 20 questions et photos de requête, évaluation et analyse des échecs, contrôle d'accès et tests, API FastAPI, Streamlit, Docker Compose |
| Les deux | – | Veille (relecture croisée des sources), relecture croisée du code et du rapport |

L'usage d'un assistant IA (Claude, via Claude Code) pour le code et la rédaction est déclaré. Chaque résultat chiffré
de ce rapport provient d'un script du dépôt et peut être reproduit avec les commandes du README.
