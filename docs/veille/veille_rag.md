# MaintiDoc – Veille sur les bonnes pratiques RAG multimodales

<p class="sub">Livrable 2 · Équipe NOMEQUIPE (Abderrahman ERRITOUNI · Yassin EL HAMZAOUI) · IA générative multimodale – EMSI 2026</p>

## 1. Méthode

**Questions posées.** Comment découper des manuels qui mêlent texte, tableaux et figures ? Comment retrouver une
figure ou une photo à partir d'une question en français ? Comment fusionner des listes de résultats hétérogènes ? Où
appliquer le contrôle d'accès ? Comment mesurer la qualité de la recherche dès la semaine 2 ?

**Outils et période.** La veille s'est déroulée du 25 novembre au 4 décembre 2026. Nous avons cherché dans la
documentation officielle des outils imposés (Qdrant), dans arXiv pour les modèles (BGE-M3, SigLIP 2, ColPali, RAGAS),
dans la documentation Microsoft Learn et dans les référentiels OWASP. Un assistant IA (Claude, via Claude Code) a
proposé des pistes. Chaque source a été ouverte et lue avant d'être retenue, et la date affichée sur la page a été
relevée dans `sources_veille.csv`. Une piste sans page vérifiable a été écartée.

**Critère de sélection.** Une pratique n'est retenue que si elle se traduit par une décision visible dans le code du
livrable 2, ou par une décision datée (semaine 3 ou 5).

## 2. Fiches thématiques

### Fiche 1 – Découpage des documents

- **Problème résolu.** Un passage trop long dilue le sens dans un seul vecteur. Un passage trop court perd son
  contexte, par exemple une étape de procédure sans le nom de l'équipement. Un tableau coupé en deux devient inutilisable.
- **Approches courantes.** Il y a d'abord les blocs de taille fixe avec chevauchement : Microsoft cite environ 600
  caractères ou 200 mots, avec 10 à 15 % de recouvrement [S3]. Viennent ensuite les blocs variables qui suivent la
  structure (titres, fins de phrase, Markdown) et le découpage sémantique. Enfin, on peut ajouter au passage le titre du
  document pour éviter la perte de contexte [S3]. Anthropic va plus loin : un modèle génère pour chaque passage une
  courte phrase de contexte. Cela réduit de 35 % les échecs de récupération sur leurs jeux de test, et de 49 % en
  ajoutant BM25 [S4].
- **Avantages et limites.** La taille fixe est simple et prévisible, mais elle coupe tableaux et listes. Le découpage
  structurel respecte les unités logiques, mais il dépend de la qualité d'extraction : sur une page scannée, la
  structure se réduit aux lignes de l'OCR. Le contexte généré par un LLM est efficace, mais il coûte un appel de modèle
  par passage.
- **Retenu pour MaintiDoc.** Nous découpons selon la structure. Chaque tableau devient un élément Markdown avec sa
  légende, et chaque figure un élément image avec sa légende. Le reste du texte est regroupé par blocs PyMuPDF jusqu'à
  **900 caractères**, avec un bloc de recouvrement. Cette taille est un peu supérieure aux 600 caractères de [S3] : une
  étape de procédure du corpus fait souvent 300 à 700 caractères avec ses valeurs, et nous voulons la garder entière.
  Avant l'embedding, on préfixe chaque élément par « titre (équipement) – page – type ». C'est la version déterministe,
  sans appel LLM, de [S3]/[S4].

### Fiche 2 – Recherche multimodale

- **Problème résolu.** Le technicien décrit un voyant, une vue éclatée ou une courbe, ou il joint une photo. La
  réponse est souvent dans une figure dont le texte extrait se réduit à la légende.
- **Approches courantes.** (a) Un encodeur texte-image de type CLIP met figures et questions dans le même espace.
  SigLIP 2 est multilingue et annonce de meilleurs résultats que SigLIP en recherche image-texte à toutes les tailles
  [S6]. (b) On peut décrire chaque image par un modèle vision-langage puis indexer la description comme du texte. (c)
  On peut aussi chercher directement sur l'image de la page entière avec des vecteurs multiples (ColPali), sans
  OCR ni découpage. Cette approche est évaluée sur le benchmark ViDoRe [S7].
- **Avantages et limites.** (a) est léger : un vecteur par image, quelques millisecondes. Il est en revanche faible sur
  les schémas techniques et les textes rendus. (b) est riche, mais coûteux à l'ingestion et sujet aux erreurs de
  description. (c) donne la meilleure qualité sur les pages visuellement riches, mais stocke beaucoup de vecteurs par
  page et occupe le GPU que nous réservons au modèle vision-langage de la semaine 3.
- **Retenu pour MaintiDoc.** Nous avons retenu l'option (a) et comparé deux encodeurs sur nos 38 éléments visuels
  (voir `benchmark_outils.csv`). Avec SigLIP 2 base, 85 % des requêtes françaises ont une figure attendue dans le
  top 5 (MRR 0,76), contre 54 % (MRR 0,44) avec CLIP multilingue ViT-B/32. SigLIP 2 est donc retenu. Les figures sont
  conservées en PNG avec leur page d'origine pour le modèle vision-langage de la semaine 3. ColPali est écarté à ce
  stade.

### Fiche 3 – Recherche hybride et fusion des résultats

- **Problème résolu.** Plusieurs listes de résultats (texte dense, texte→image, photo→image, éventuellement mots-clés)
  ont des scores incomparables entre elles. Les codes d'alarme comme `C-01` ou `P-02` sont aussi mal servis par les
  embeddings denses seuls.
- **Approches courantes.** La Reciprocal Rank Fusion (RRF) ne regarde que les rangs. Qdrant l'implémente dans sa Query
  API avec un poids optionnel par liste, ainsi qu'une fusion par distribution des scores (DBSF) [S2]. La recherche
  hybride combine un vecteur dense avec BM25 ou un vecteur creux [S2]. BGE-M3 produit lui-même des représentations
  denses, creuses et multi-vecteurs [S5]. [S4] montre l'intérêt d'ajouter BM25 et un reclassement.
- **Avantages et limites.** RRF est robuste et sans apprentissage, mais une liste peu fiable pèse autant qu'une bonne.
  C'est précisément ce que nous avons observé : à poids égaux, les photos du corpus et les pages scannées évinçaient les
  tableaux pertinents (Recall@5 de 0,79). Un vrai mode hybride avec BM25 demande un index supplémentaire et un réglage
  de plus.
- **Retenu pour MaintiDoc.** Nous appliquons une **RRF pondérée** (k = 60) : poids 1 pour le texte et 0,5 pour les deux
  listes visuelles. Le filtre d'accès est passé à chaque sous-requête. La recherche hybride avec mots-clés est
  reportée en semaine 5, quand l'évaluation complète permettra de mesurer son gain sur les questions à code d'alarme.

### Fiche 4 – Métadonnées et contrôle d'accès

- **Problème résolu.** Un technicien ne doit jamais voir un document d'un autre groupe : ni dans les résultats, ni dans
  une miniature, ni à l'ouverture d'une page. Le système doit aussi pouvoir filtrer par équipement, famille ou version.
- **Approches courantes.** Le post-filtrage retire les résultats interdits après la recherche. Le filtrage intégré à la
  requête vectorielle applique la condition pendant le parcours de l'index. Qdrant recommande des index de payload sur
  les champs filtrés, créés avant l'ingestion, et fournit la condition *Match Any* pour tester l'appartenance à une
  liste de valeurs [S1].
- **Avantages et limites.** Le post-filtrage est simple, mais il peut renvoyer moins de k résultats. Surtout, il fait
  transiter des documents interdits dans le système. Le filtrage intégré garantit k résultats autorisés, mais il exige
  des métadonnées propres et cohérentes avec l'inventaire.
- **Retenu pour MaintiDoc.** Chaque point Qdrant porte `groupe_acces`, `document_id`, `version`, `page`,
  `type_element`, `equipement_id` et `famille_equipement`, repris de `inventaire.csv`. Les champs filtrés sont indexés.
  Chaque requête porte `MatchAny(groupes de l'utilisateur)`, et un test vérifie que le filtre est présent dans les
  trois appels Qdrant. L'API contrôle à nouveau le groupe à l'ouverture d'une page ou d'une image (HTTP 403,
  journalisé dans PostgreSQL).

### Fiche 5 – Évaluation de la recherche

- **Problème résolu.** Sans jeu de test, on ne peut ni comparer deux réglages ni détecter une régression.
- **Approches courantes.** Pour la recherche, on utilise un jeu de questions annotées avec les éléments attendus et des
  métriques de rang (Recall@k, MRR, nDCG). Pour les réponses, des métriques sans référence comme la fidélité au
  contexte ou la pertinence de la réponse et du contexte, calculées par un LLM juge : c'est le cadre RAGAS [S8].
- **Avantages et limites.** Les métriques de rang sont déterministes et peu coûteuses, mais elles dépendent de
  l'annotation : une page pertinente non annotée compte comme un échec. Les métriques à LLM juge couvrent la réponse,
  mais elles sont bruitées et coûteuses.
- **Retenu pour MaintiDoc.** Notre jeu compte 20 questions, dont 7 avec photo, 3 contradictoires, 2 ambiguës et 1 cas
  d'accès refusé. Un script calcule Recall@5 et MRR@10 au niveau (document, page) pour les deux configurations.
  RAGAS est reporté à la semaine 5, quand les réponses générées existeront. Le document piégé du corpus servira aussi
  à tester l'injection indirecte : OWASP la classe au premier rang des risques des applications LLM et recommande de
  traiter le contenu récupéré comme non fiable [S9].

## 3. Tableau de synthèse

| Bonne pratique | Sources | Décision | Justification pour MaintiDoc |
|---|---|---|---|
| Découper selon la structure : tableaux, figures, blocs | [S3] | Appliquée | Manuels organisés en sections et tableaux numérotés ; `extraction.py` (`find_tables`, figures, passages) |
| Passages de taille bornée avec léger recouvrement | [S3] | Appliquée | 900 caractères, 1 bloc de recouvrement : une étape de procédure reste entière |
| Ajouter le contexte du document au passage avant l'embedding | [S3], [S4] | Appliquée | Préfixe « titre (équipement) – page – type » (`texte_a_indexer`), sans coût LLM |
| Filtrer dans la requête vectorielle, avec index de payload | [S1] | Appliquée | `MatchAny` sur `groupe_acces` dans les 3 sous-requêtes ; 6 tests `pytest` |
| Fusion RRF, pondérée selon la fiabilité des listes | [S2] | Appliquée | Poids 1 / 0,5 / 0,5 ; Recall@5 de la fusion passé de 0,79 à 0,89 |
| Encodeur texte-image multilingue récent | [S6] | Appliquée | SigLIP 2 retenu après benchmark (MRR texte→image 0,76 contre 0,44) |
| Recherche hybride dense + mots-clés (BM25 / creux) | [S2], [S4], [S5] | Reportée (S5) | Utile pour les codes `C-01`, `P-02` : à mesurer avec l'évaluation complète |
| Reclassement (reranking) des candidats | [S4] | Reportée (S5) | Hors périmètre du L2 ; candidat pour corriger les échecs de rang (Q02, Q14) |
| Recherche directe sur l'image de page (ColPali) | [S7] | Écartée | Multi-vecteurs coûteux ; GPU de 12 Go réservé au VLM ; seulement 8 pages scannées |
| Évaluer les réponses (fidélité, pertinence) avec RAGAS | [S8] | Reportée (S5) | Pas de génération en semaine 2 ; Recall@5 et MRR@10 appliqués dès maintenant |
| Traiter le contenu récupéré comme non fiable (injection indirecte) | [S9] | Reportée (S3) | Prompt système et citations obligatoires ; `note_maintenance_piegee` dans le jeu de test |

## 4. Sources

Les URL ont toutes été ouvertes le 4 décembre 2026 ; le détail figure dans `sources_veille.csv`.

- **[S1]** Qdrant. *Filtering* – documentation officielle. https://qdrant.tech/documentation/search/filtering/
- **[S2]** Qdrant. *Hybrid and Multi-Stage Queries* (RRF pondérée, DBSF) – documentation officielle.
  https://qdrant.tech/documentation/search/hybrid-queries/
- **[S3]** Microsoft. *Chunk large documents for RAG and vector search* – Microsoft Learn, mis à jour en novembre 2026.
  https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-chunk-documents
- **[S4]** Anthropic. *Introducing Contextual Retrieval*, 19 septembre 2024.
  https://www.anthropic.com/research/contextual-retrieval
- **[S5]** J. Chen, S. Xiao, P. Zhang et al. *M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity
  Text Embeddings Through Self-Knowledge Distillation*, arXiv:2402.03216, 2024. https://arxiv.org/abs/2402.03216
- **[S6]** M. Tschannen, A. Gritsenko, X. Wang et al. *SigLIP 2: Multilingual Vision-Language Encoders with Improved
  Semantic Understanding, Localization, and Dense Features*, arXiv:2502.14786, 2025. https://arxiv.org/abs/2502.14786
- **[S7]** M. Faysse, H. Sibille, T. Wu et al. *ColPali: Efficient Document Retrieval with Vision Language Models*,
  arXiv:2407.01449, 2024. https://arxiv.org/abs/2407.01449
- **[S8]** S. Es, J. James, L. Espinosa-Anke, S. Schockaert. *Ragas: Automated Evaluation of Retrieval Augmented
  Generation*, arXiv:2309.15217, 2023. https://arxiv.org/abs/2309.15217
- **[S9]** OWASP Gen AI Security Project. *LLM01:2025 Prompt Injection*. https://genai.owasp.org/llmrisk/llm01-prompt-injection/
