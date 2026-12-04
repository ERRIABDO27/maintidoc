"""Famille 1 : pompes centrifuges Fluvex CP-50 (POMPE-A-01) et CP-80 (POMPE-B-02)."""
from __future__ import annotations

from . import figures as F
from .referentiel import CODES_POMPES, EQUIPEMENTS, HISTORIQUES, VOYANTS_POMPES
from .rendu import COVER, FIG, H, H3, P, SP, TAB, UL, WARN, Doc

ENT = "FLUVEX – Documentation technique pompes centrifuges"
INT = "Service maintenance – Site industriel de démonstration"
GRP = "techniciens_pompes ; responsables"


def meta(**kw):
    base = dict(famille_equipement="pompes", dossier="famille_1", groupe_acces=GRP, usage_test="normal",
                remarques="", scanne=False, corrections="aucune")
    base.update(kw)
    return base


def _codes_table():
    return [["Code", "Libellé", "Voyant", "Condition", "Causes probables", "Action"]] + [list(c) for c in CODES_POMPES]


def _voyants_table():
    return [["Voyant", "Couleur", "État", "Signification"]] + [list(v) for v in VOYANTS_POMPES]


def manuel(eq_id: str, doc_id: str, version: str, proc_vidange: str):
    e = EQUIPEMENTS[eq_id]
    m = e["modele"]
    pages = [
        [COVER(titre=f"Manuel d'utilisation et de maintenance<br/>Pompe centrifuge {e['marque']} {m}",
               sous_titre="Pompe monocellulaire à palier lubrifié à l'huile – entraînement par moteur asynchrone",
               infos=[["Modèle", m], ["Équipement (site)", f"{eq_id} – {e['site']}"], ["N° de série", e["serie"]],
                      ["Année de fabrication", str(e["annee"])], ["Version du manuel", version], ["Langue", "Français"]],
               note="Lire intégralement ce manuel avant toute intervention. Conserver le manuel à proximité de la "
                    "pompe. Les procédures détaillées (vidange, garniture, amorçage, alignement) sont fournies dans "
                    "des documents séparés référencés dans ce manuel.")],
        [H("1. Sommaire"),
         TAB("Sommaire du manuel", [["Chapitre", "Page"], ["2. Consignes de sécurité", "2"],
                                    ["3. Description et caractéristiques", "3"], ["4. Vue éclatée", "4"],
                                    ["5. Courbe caractéristique et limites", "5"], ["6. Installation", "6"],
                                    ["7. Mise en service", "7"], ["8. Panneau de commande et voyants", "8"],
                                    ["9. Codes d'alarme", "9"], ["10. Maintenance préventive", "10"],
                                    ["11. Dépannage et pièces de rechange", "11"]], [12, 3]),
         H("2. Consignes de sécurité"),
         WARN("DANGER – Avant toute intervention, consigner électriquement la pompe (sectionneur Q1 cadenassé) "
              "et hydrauliquement (vannes V-101 et V-103 fermées), puis vérifier l'absence de pression au manomètre PI-101."),
         UL(["Porter les EPI : lunettes, gants résistants aux hydrocarbures, chaussures de sécurité.",
             f"Ne jamais faire fonctionner la pompe à sec : la garniture mécanique {e['garniture']} serait détruite en moins d'une minute.",
             f"Ne pas dépasser la pression maximale de refoulement de {e['pmax']} bar ni la température de fluide de {e['tmax']} °C.",
             "Laisser refroidir le corps de pompe et le palier (température < 40 °C) avant toute intervention.",
             "Seul un personnel habilité peut intervenir sur l'armoire électrique."])],
        [H("3. Description et caractéristiques"),
         P(f"La pompe {m} est une pompe centrifuge monocellulaire à aspiration axiale et refoulement radial. La roue "
           f"fermée est montée en porte-à-faux sur un arbre supporté par un palier à deux roulements lubrifiés par bain "
           f"d'huile ({e['huile']}). L'étanchéité d'arbre est assurée par une garniture mécanique simple {e['garniture']}. "
           f"La pompe est entraînée par un moteur asynchrone de {e['puissance']} via un accouplement élastique."),
         TAB(f"Caractéristiques techniques {m}",
             [["Grandeur", "Valeur"], ["Débit nominal", f"{e['debit']} m³/h"], ["Hauteur manométrique nominale", f"{e['hmt']} m"],
              ["Puissance moteur", e["puissance"]], ["Vitesse de rotation", f"{e['vitesse']} tr/min"],
              ["Courant nominal (400 V)", e["courant"]], ["Pression maximale de refoulement", f"{e['pmax']} bar"],
              ["Température maximale du fluide", f"{e['tmax']} °C"], ["Lubrifiant du palier", f"{e['huile']} – {e['vol_huile']}"],
              ["Garniture mécanique", e["garniture"]], ["Masse groupe complet", f"{e['masse']} kg"]], [8, 7])],
        [H("4. Vue éclatée"),
         FIG(f"Vue éclatée du groupe motopompe {m}",
             F.vue_eclatee_pompe(f"{e['marque']} {m}", ["1 Volute", "2 Roue", f"3 Garniture {e['garniture']}",
                                                        "4 Palier à bain d'huile", "5 Bouchon de vidange",
                                                        "6 Accouplement élastique", "7 Moteur", "8 Voyant de niveau d'huile"])),
         P("Le bouchon de vidange (repère 5) est situé sous le palier ; le voyant de niveau d'huile (repère 8) est "
           "placé sur la face latérale du palier. Le niveau correct se situe au milieu du voyant, pompe arrêtée."),
         P("Les repères de cette figure sont utilisés dans toutes les procédures Fluvex de la gamme CP.")],
        [H("5. Courbe caractéristique et limites de fonctionnement"),
         FIG(f"Courbe hauteur-débit et rendement de la pompe {m}", F.courbe_hq(e["debit"], e["hmt"], m)),
         UL([f"Plage de débit admissible : 30 % à 120 % du débit nominal ({e['debit']} m³/h).",
             "En dessous de 30 % du débit nominal, l'échauffement du fluide et les vibrations augmentent (risque P-03 / P-04).",
             "Au-delà de 120 %, le risque de cavitation augmente : bruit de gravier, chute de hauteur, érosion de la roue.",
             "La vanne de refoulement V-103 ne doit jamais rester fermée plus de 30 secondes pompe en marche (alarme P-01)."])],
        [H("6. Installation"),
         P("La pompe est installée en charge sur une bâche (niveau minimal 0,5 m au-dessus de l'axe d'aspiration). "
           "La tuyauterie d'aspiration doit être la plus courte possible, sans point haut ni coude à moins de 5 diamètres de la bride."),
         UL(["Fixer le châssis sur un massif plan ; caler pour un défaut de planéité < 0,2 mm.",
             "Raccorder les tuyauteries sans contrainte sur les brides (supports indépendants).",
             "Contrôler l'alignement pompe-moteur après serrage du châssis (voir procédure d'alignement).",
             "Raccorder le moteur selon le schéma électrique ; vérifier le sens de rotation (flèche sur la volute).",
             f"Remplir le palier d'huile {e['huile']} jusqu'au milieu du voyant ({e['vol_huile']})."])],
        [H("7. Mise en service"),
         UL(["Ouvrir complètement la vanne d'aspiration V-101 ; laisser la vanne de refoulement V-103 ouverte à 25 %.",
             "Amorcer la pompe : purger l'air par le bouchon de purge supérieur jusqu'à écoulement continu (procédure d'amorçage).",
             "Démarrer par le bouton MARCHE ; le voyant V1 vert fixe doit s'allumer en moins de 10 secondes.",
             "Ouvrir progressivement V-103 jusqu'au point de fonctionnement ; contrôler la pression au PI-101.",
             f"Contrôler le courant absorbé (≤ {e['courant']}) et l'absence de fuite à la garniture.",
             "Après 2 heures, relever la température du palier (normale : 50 à 70 °C)."]),
         WARN("Si le voyant V2 passe à l'orange clignotant au démarrage, arrêter immédiatement : la pompe n'est pas "
              "amorcée (code P-02). Un fonctionnement à sec détruit la garniture mécanique.")],
        [H("8. Panneau de commande et voyants"),
         FIG(f"Panneau de commande Fluvex PC-2 de la pompe {m}",
             F.panneau("FLUVEX", "PC-2", [("V1", "vert", "Marche"), ("V2", "orange", "Avertissement"),
                                          ("V3", "off", "Défaut")], "P-02  ASPI"), 13),
         TAB("Signification des voyants du panneau PC-2", _voyants_table(), [1.6, 1.8, 2.0, 11.6])],
        [H("9. Codes d'alarme"),
         P("Le code actif est affiché sur l'afficheur du panneau PC-2. Plusieurs codes peuvent correspondre au même "
           "voyant : toujours lire l'afficheur avant d'intervenir."),
         TAB(f"Codes d'alarme de la pompe {m}", _codes_table(), [1.3, 2.6, 2.3, 3.2, 3.8, 3.8])],
        [H("10. Maintenance préventive"),
         TAB("Opérations de maintenance préventive",
             [["Opération", "Périodicité", "Référence"],
              ["Contrôle visuel fuites, bruit, niveau d'huile", "Hebdomadaire", "Ronde technicien"],
              ["Relevé température palier et vibrations", "Mensuelle", "guide_diagnostic_vibrations"],
              ["Vidange de l'huile du palier", "3000 h ou 12 mois", proc_vidange],
              ["Contrôle alignement pompe-moteur", "Annuelle", "proc_alignement_accouplement"],
              ["Remplacement garniture mécanique", "Sur alarme P-05 ou fuite visible", "proc_garniture_mecanique"],
              ["Remplacement des roulements", "25 000 h", "Atelier"]], [7, 4, 6]),
         P(f"La vidange du palier se fait pompe consignée et refroidie, selon la procédure {proc_vidange}. Le couple de "
           "serrage du bouchon de vidange est indiqué dans cette procédure, qui fait foi en cas de divergence avec un "
           "document plus ancien.")],
        [H("11. Dépannage et pièces de rechange"),
         TAB("Aide au dépannage",
             [["Symptôme", "Cause possible", "Remède"],
              ["La pompe ne débite pas", "Pompe désamorcée, vanne V-101 fermée", "Réamorcer, ouvrir V-101 (code P-02)"],
              ["Débit insuffisant", "Roue usée, cavitation, sens de rotation inversé", "Contrôler NPSH et sens de rotation"],
              ["Bruit de gravier", "Cavitation", "Augmenter le niveau de bâche, réduire le débit"],
              ["Palier chaud", "Huile dégradée ou niveau bas", "Vidange (code P-03)"],
              ["Fuite à l'arbre", "Garniture usée", "Remplacer la garniture (code P-05)"]], [4.5, 6, 6.5]),
         TAB("Pièces de rechange recommandées",
             [["Repère", "Désignation", "Référence"], ["2", f"Roue {m}", f"FX-{m}-RO"],
              ["3", f"Garniture mécanique {e['garniture']}", f"FX-{e['garniture']}"],
              ["4", "Jeu de roulements palier", f"FX-{m}-RLT"], ["5", "Bouchon de vidange + joint cuivre", "FX-BV-12"],
              ["6", "Élément élastique d'accouplement", f"FX-{m}-ACC"]], [2, 9, 5])],
    ]
    return Doc(doc_id, f"Manuel d'utilisation et de maintenance pompe {m}", version, ENT, pages)


def proc_vidange_v1():
    e = EQUIPEMENTS["POMPE-A-01"]
    pages = [
        [H("Procédure P-VID-A – Vidange de l'huile du palier – pompe CP-50 (POMPE-A-01)"),
         TAB("Identification", [["Rubrique", "Contenu"], ["Version", "v1 – juin 2023"], ["Équipement", "POMPE-A-01"],
                                ["Durée estimée", "1 h 30"], ["Intervenants", "1 technicien pompes"]], [5, 11]),
         H3("Objet"), P("Remplacer l'huile du palier de la pompe CP-50 afin de garantir la lubrification des roulements."),
         H3("Périodicité"), P("Toutes les 2000 heures de fonctionnement ou tous les 6 mois."),
         H3("Équipements de protection"), UL(["Gants nitrile", "Lunettes de sécurité", "Bac de rétention 2 L"]),
         WARN("Consigner la pompe avant intervention (fiche de consignation pompes).")],
        [H("Déroulement"),
         UL(["1. Arrêter et consigner la pompe ; attendre le refroidissement du palier (< 40 °C).",
             "2. Placer le bac de rétention sous le bouchon de vidange (repère 5).",
             "3. Dévisser le bouchon de vidange et laisser s'écouler l'huile usagée pendant 10 minutes.",
             "4. Remplacer le joint cuivre du bouchon.",
             "5. Revisser le bouchon de vidange et le serrer au couple de 25 N·m.",
             "6. Remplir avec de l'huile ISO VG 46 jusqu'au milieu du voyant de niveau (environ 0,35 L).",
             "7. Déconsigner, démarrer la pompe et vérifier l'absence de fuite après 15 minutes."]),
         TAB("Valeurs de référence (v1)", [["Paramètre", "Valeur"], ["Couple de serrage bouchon", "25 N·m"],
                                           ["Huile", "ISO VG 46"], ["Quantité", "0,35 L"], ["Périodicité", "2000 h / 6 mois"]], [8, 8])],
        [H("Contrôle final et traçabilité"),
         UL(["Noter la date, les heures de fonctionnement et la quantité d'huile dans l'ordre de travail.",
             "Éliminer l'huile usagée dans la filière déchets dangereux du site.",
             "Signaler toute présence de particules métalliques dans l'huile au responsable maintenance."]),
         P("Document rédigé par le service maintenance – version 1. Cette version sera revue après retour d'expérience.")],
    ]
    return Doc("proc_vidange_a_v1", "Procédure de vidange du palier pompe A (v1)", "v1 (2023-06)", INT, pages)


def proc_vidange_v2():
    pages = [
        [H("Procédure P-VID-A – Vidange de l'huile du palier – pompe CP-50 (POMPE-A-01)"),
         TAB("Identification", [["Rubrique", "Contenu"], ["Version", "v2 – février 2025 (remplace la v1 de juin 2023)"],
                                ["Équipement", "POMPE-A-01"], ["Durée estimée", "1 h 30"], ["Intervenants", "1 technicien pompes"]], [5, 11]),
         H3("Objet"), P("Remplacer l'huile du palier de la pompe CP-50 et contrôler l'état des roulements."),
         H3("Périodicité"), P("Toutes les 3000 heures de fonctionnement ou tous les 12 mois, et sur alarme P-03 si l'huile est dégradée."),
         H3("Équipements de protection"), UL(["Gants nitrile", "Lunettes de sécurité", "Bac de rétention 2 L", "Clé dynamométrique 10-60 N·m"])],
        [H("Préparation et consignation"),
         UL(["Arrêter la pompe depuis le panneau PC-2 ; vérifier que le voyant V1 est éteint.",
             "Consigner électriquement (Q1 cadenassé) et hydrauliquement (V-101 et V-103 fermées).",
             "Attendre que le palier soit à moins de 40 °C."]),
         FIG("Localisation du bouchon de vidange (repère 5) et du voyant de niveau (repère 8)",
             F.vue_eclatee_pompe("FLUVEX CP-50", ["1 Volute", "2 Roue", "3 Garniture GM-28", "4 Palier", "5 Bouchon de vidange",
                                                  "6 Accouplement", "7 Moteur", "8 Voyant de niveau"]))],
        [H("Vidange et remplissage"),
         UL(["1. Placer le bac de rétention sous le bouchon de vidange (repère 5).",
             "2. Dévisser le bouchon et laisser s'écouler l'huile 10 minutes ; observer l'aspect de l'huile.",
             "3. Nettoyer le bouchon magnétique et remplacer le joint cuivre (réf. FX-BV-12).",
             "4. Revisser le bouchon et le serrer au couple de 35 N·m à la clé dynamométrique.",
             "5. Remplir avec de l'huile ISO VG 68 jusqu'au milieu du voyant de niveau (0,35 L).",
             "6. Déconsigner, démarrer, contrôler l'absence de fuite et la température du palier après 2 h."]),
         TAB("Valeurs de référence (v2)", [["Paramètre", "Valeur"], ["Couple de serrage bouchon", "35 N·m"],
                                           ["Huile", "ISO VG 68"], ["Quantité", "0,35 L"], ["Périodicité", "3000 h / 12 mois"]], [8, 8]),
         WARN("Le couple de 25 N·m indiqué dans la version 1 provoquait des suintements au joint : il est remplacé par 35 N·m.")],
        [H("Historique des révisions"),
         TAB("Révisions de la procédure", [["Version", "Date", "Modification"],
                                           ["v1", "2023-06", "Création"],
                                           ["v2", "2025-02", "Couple 25 → 35 N·m ; huile ISO VG 46 → ISO VG 68 (conforme au manuel) ; périodicité 2000 h → 3000 h"]],
             [2, 2.5, 11.5])],
    ]
    return Doc("proc_vidange_a_v2", "Procédure de vidange du palier pompe A (v2)", "v2 (2025-02)", INT, pages)


def proc_garniture():
    pages = [
        [H("Procédure P-GAR – Remplacement de la garniture mécanique – pompes CP-50 et CP-80"),
         P("Cette procédure s'applique aux garnitures GM-28 (CP-50, POMPE-A-01) et GM-38 (CP-80, POMPE-B-02). Elle est "
           "déclenchée par l'alarme P-05 (détecteur de fuite LS-105) ou par une fuite visible supérieure à 10 gouttes par minute."),
         TAB("Moyens nécessaires", [["Élément", "Détail"], ["Durée", "4 h (CP-50) / 5 h (CP-80)"], ["Intervenants", "2 techniciens pompes"],
                                    ["Pièces", "Garniture complète, joint de volute, joints toriques"],
                                    ["Outillage", "Extracteur de roue, clé dynamométrique, graisse silicone"]], [4, 12]),
         WARN("Consignation obligatoire. Vidanger le corps de pompe avant ouverture.")],
        [H("Constitution de la garniture"),
         FIG("Coupe de la garniture mécanique GM-28", F.garniture("GM-28")),
         P("Les faces de frottement (repères 1 et 2) ne doivent jamais être touchées à mains nues. Le grain fixe en carbure "
           "de silicium est monté dans le flasque ; le grain tournant en carbone est entraîné par la bague (repère 5).")],
        [H("Déroulement"),
         UL(["1. Consigner la pompe et vidanger le corps de pompe.", "2. Déposer l'accouplement puis désolidariser le palier de la volute.",
             "3. Extraire la roue (écrou de roue : filetage à gauche).", "4. Déposer l'ancienne garniture et nettoyer le logement.",
             "5. Lubrifier les joints toriques à la graisse silicone uniquement (jamais d'huile minérale sur l'EPDM).",
             "6. Monter le grain fixe, puis le grain tournant ; respecter la cote de montage de 37,5 mm (GM-28) ou 42 mm (GM-38).",
             "7. Remonter la roue (couple écrou : 60 N·m CP-50 ; 90 N·m CP-80) puis le palier sur la volute.",
             "8. Contrôler l'alignement de l'accouplement."])],
        [H("Remise en service"),
         UL(["Amorcer la pompe avant tout démarrage (procédure d'amorçage).", "Démarrer, observer la garniture pendant 30 minutes.",
             "Une légère humidité est normale pendant le rodage (2 heures) ; une fuite continue ne l'est pas.",
             "Acquitter l'alarme P-05 sur le panneau PC-2."])],
    ]
    return Doc("proc_garniture_mecanique", "Remplacement de la garniture mécanique pompes CP", "v1.1 (2024-04)", INT, pages)


def proc_amorcage():
    pages = [
        [H("Procédure P-AMO – Amorçage des pompes CP-50 et CP-80"),
         P("L'amorçage consiste à remplir complètement de liquide le corps de pompe et la tuyauterie d'aspiration. Une "
           "pompe non amorcée déclenche l'alarme P-02 (voyant V2 orange clignotant) et risque une marche à sec."),
         H3("Quand amorcer ?"), UL(["Première mise en service ou après vidange du corps de pompe.",
                                   "Après une alarme P-02.", "Après une intervention sur la tuyauterie d'aspiration."])],
        [H("Déroulement"),
         UL(["1. Vérifier le niveau de la bâche T-100 (supérieur au repère bas LSL-100).",
             "2. Ouvrir complètement la vanne d'aspiration V-101.", "3. Ouvrir le bouchon de purge situé en partie haute de la volute.",
             "4. Laisser l'air s'échapper jusqu'à écoulement continu de liquide, sans bulles.",
             "5. Refermer le bouchon de purge (couple 20 N·m).", "6. Tourner l'arbre à la main pour libérer les bulles résiduelles, puis répéter les étapes 3 à 5.",
             "7. Démarrer la pompe et vérifier que V2 ne clignote plus dans les 30 secondes."])],
        [H("Si l'alarme P-02 persiste"),
         TAB("Recherche de cause", [["Constat", "Cause probable", "Action"],
                                    ["Bâche au niveau bas", "Alimentation de la bâche insuffisante", "Rétablir le niveau"],
                                    ["Bulles permanentes à la purge", "Prise d'air sur l'aspiration", "Contrôler joints de brides"],
                                    ["V-101 difficile à manœuvrer", "Vanne partiellement fermée", "Ouvrir complètement V-101"]], [5, 5.5, 5.5])],
    ]
    return Doc("proc_amorcage_pompes", "Procédure d'amorçage des pompes CP", "v1.0 (2024-01)", INT, pages)


def proc_alignement():
    pages = [
        [H("Procédure P-ALI – Contrôle et correction de l'alignement pompe-moteur"),
         P("Un désalignement est la première cause de vibrations élevées (alarme P-04) et d'usure prématurée des roulements "
           "et de l'élément élastique d'accouplement."),
         TAB("Tolérances d'alignement", [["Défaut", "Tolérance"], ["Radial (décalage)", "≤ 0,05 mm"],
                                         ["Angulaire", "≤ 0,05 mm pour 100 mm"], ["Entrefer accouplement", "3 ± 0,5 mm"]], [8, 8])],
        [H("Principe de mesure"), FIG("Mesure du défaut d'alignement au comparateur", F.alignement()),
         P("La mesure se fait au comparateur fixé sur le moyeu côté pompe, en relevant les valeurs à 0°, 90°, 180° et 270°.")],
        [H("Correction"),
         UL(["Corriger d'abord le défaut angulaire vertical par cales sous les pattes du moteur.",
             "Corriger ensuite le défaut radial vertical, puis les défauts horizontaux par déplacement latéral.",
             "Serrer les pattes du moteur en croix et refaire une mesure complète.", "Consigner les valeurs finales dans l'ordre de travail."])],
    ]
    return Doc("proc_alignement_accouplement", "Alignement pompe-moteur – procédure", "v1.0 (2024-06)", INT, pages)


def fiche_consignation():
    pages = [
        [H("Fiche sécurité FS-01 – Consignation des groupes motopompes"),
         WARN("Toute intervention sur une pompe impose une double consignation : électrique ET hydraulique."),
         TAB("Étapes de consignation", [["Étape", "Action", "Vérification"],
                                        ["1. Préparer", "Identifier l'équipement (POMPE-A-01 / POMPE-B-02) et prévenir l'exploitation", "Bon de consignation signé"],
                                        ["2. Séparer", "Ouvrir le sectionneur Q1", "Q1 en position 0"],
                                        ["3. Condamner", "Cadenas personnel + étiquette sur Q1", "Clé conservée par l'intervenant"],
                                        ["4. Isoler", "Fermer V-101 et V-103, cadenasser les volants", "Volants condamnés"],
                                        ["5. Purger", "Ouvrir la purge, attendre P = 0 bar", "PI-101 à zéro"],
                                        ["6. Vérifier", "Essai de démarrage local : la pompe ne doit pas démarrer", "Absence de démarrage"]], [3, 8, 5])],
        [H("Déconsignation"),
         UL(["Vérifier que l'outillage est retiré et que les carters sont remontés.", "Retirer les cadenas hydrauliques puis électriques.",
             "Informer l'exploitation avant remise en marche.", "Remplir l'ordre de travail."]),
         P("Les codes d'alarme actifs doivent être acquittés depuis le panneau PC-2 après remise en service.")],
    ]
    return Doc("fiche_securite_consignation_pompes", "Fiche sécurité – consignation des pompes", "v2.0 (2024-02)", INT, pages)


def fiche_huile():
    pages = [
        [H("Fiche de données de sécurité simplifiée – Huile Fluvex Lub-68 (ISO VG 68)"),
         TAB("Identification et dangers", [["Rubrique", "Contenu"], ["Produit", "Huile minérale pour paliers, ISO VG 68"],
                                           ["Usage", "Lubrification des paliers de pompes CP-50 et CP-80"],
                                           ["Dangers", "Non classée dangereuse ; peut irriter la peau en contact prolongé"],
                                           ["Point d'éclair", "> 200 °C"]], [5, 11]),
         H3("Premiers secours"), UL(["Contact cutané : laver à l'eau et au savon.", "Projection oculaire : rincer 15 minutes.",
                                     "Ingestion : ne pas faire vomir, consulter un médecin."])],
        [H("Manipulation, stockage, élimination"),
         UL(["Stocker à l'abri de la chaleur, dans des bidons fermés, sur rétention.", "Porter des gants nitrile.",
             "Les huiles usagées sont des déchets dangereux : collecte dans les fûts identifiés « huiles usagées ».",
             "En cas de déversement, utiliser un absorbant et éviter tout rejet au réseau."])],
    ]
    return Doc("fiche_securite_huile_palier", "FDS simplifiée huile palier Fluvex Lub-68", "v1 (2024-03)", ENT, pages)


def schema_hydro():
    e = EQUIPEMENTS["POMPE-A-01"]
    pages = [[H("Schéma hydraulique de l'installation – POMPE-A-01"),
              FIG("Schéma de principe hydraulique (P&ID) de la station de relevage POMPE-A-01", F.schema_hydraulique("POMPE-A-01", e["pmax"])),
              TAB("Repères instrumentation", [["Repère", "Désignation"], ["LSL-100", "Niveau bas bâche (alarme P-02)"],
                                              ["PI-101", "Manomètre aspiration"], ["PT-102", "Transmetteur pression refoulement (P-01)"],
                                              ["TT-103", "Sonde température palier (P-03)"], ["FT-104", "Débitmètre"]], [4, 12])]]
    return Doc("schema_hydraulique_pompe_a", "Schéma hydraulique POMPE-A-01", "rév. C (2024-05)", INT, pages)


def schema_elec():
    pages = [[H("Schéma électrique simplifié – armoire POMPE-B-02"),
              FIG("Schéma électrique de puissance et de commande POMPE-B-02", F.schema_electrique("Armoire AR-PB02", "15 kW")),
              P("Le variateur VAR1 limite le courant à 1,15 × In ; au-delà pendant 5 s, l'automate déclenche l'alarme P-06 et "
                "allume V3 rouge fixe. L'arrêt d'urgence AU1 coupe directement la commande du variateur (catégorie 0).")]]
    return Doc("schema_electrique_pompe_b", "Schéma électrique POMPE-B-02", "rév. B (2023-10)", INT, pages)


def historique(eq_id: str, doc_id: str, serie_vals, seuil, unite, titre_courbe):
    h = HISTORIQUES[eq_id]
    dates = [x[0] for x in h]
    pages = [[H(f"Historique des interventions – {eq_id}"),
              P(f"Extraction de la GMAO au 2026-11-30. Les techniciens sont identifiés par un code anonyme. Équipement : "
                f"{eq_id} ({EQUIPEMENTS[eq_id]['marque']} {EQUIPEMENTS[eq_id]['modele']}, {EQUIPEMENTS[eq_id]['site']})."),
              TAB(f"Interventions {eq_id}", [["Date", "N° OT", "Type", "Description", "Tech.", "Durée"]] + [list(x) for x in h],
                  [2.2, 2.4, 2.2, 6.8, 1.2, 1.4])],
             [H("Tendance et synthèse"),
              FIG(titre_courbe, F.tendance(titre_courbe, dates, serie_vals, seuil, unite)),
              P("Synthèse : les alarmes récurrentes sont à rapprocher des procédures et des codes d'alarme du manuel. Toute "
                "nouvelle intervention doit faire l'objet d'un ticket validé par le responsable maintenance.")]]
    return Doc(doc_id, f"Historique des interventions {eq_id}", "extraction 2026-11", INT, pages)


def guide_vibrations():
    pages = [
        [H("Guide de diagnostic vibratoire – pompes centrifuges"),
         P("Ce guide aide à interpréter les mesures vibratoires mensuelles et l'alarme P-04. Les mesures se font en vitesse "
           "efficace (mm/s) sur le palier, dans les directions horizontale, verticale et axiale."),
         TAB("Seuils (machines < 15 kW sur massif rigide)", [["Zone", "Vitesse efficace", "Action"], ["A – bon", "< 1,4 mm/s", "Aucune"],
                                                             ["B – acceptable", "1,4 à 2,8 mm/s", "Surveillance"],
                                                             ["C – alerte", "2,8 à 4,5 mm/s", "Planifier une intervention"],
                                                             ["D – danger", "> 4,5 mm/s (P-04)", "Arrêt et diagnostic"]], [4, 5, 7])],
        [H("Lecture d'un spectre"), FIG("Exemple de spectre vibratoire sur palier de pompe (2900 tr/min)", F.spectre_vibratoire()),
         P("Un pic dominant à 1× la fréquence de rotation (48,3 Hz) indique un balourd ; un pic à 2× indique plutôt un "
           "désalignement ; la fréquence BPFO signale un défaut de bague extérieure de roulement.")],
        [H("Tableau de diagnostic"),
         TAB("Défauts courants et signatures", [["Défaut", "Signature", "Contrôle"], ["Balourd", "1× radial dominant", "Inspection roue"],
                                                ["Désalignement", "2× et axial élevé", "Procédure d'alignement"],
                                                ["Roulement", "BPFO / BPFI, bruit de fond", "Remplacement roulements"],
                                                ["Cavitation", "Large bande haute fréquence, bruit de gravier", "NPSH, niveau de bâche"]], [4, 6, 6])],
    ]
    return Doc("guide_diagnostic_vibrations", "Guide de diagnostic vibratoire des pompes", "v1.0 (2025-05)", INT, pages)


def plan_preventif():
    pages = [
        [H("Plan de maintenance préventive 2027 – pompes (document de pilotage)"),
         P("Document réservé aux responsables maintenance : budget, charge et calendrier prévisionnel."),
         TAB("Calendrier 2027", [["Mois", "POMPE-A-01", "POMPE-B-02", "Charge (h)"], ["Février", "Vibrations", "Vibrations", "1"],
                                 ["Mars", "Vidange palier (v2)", "–", "1,5"], ["Avril", "–", "Vidange palier", "2"],
                                 ["Juin", "Alignement", "Alignement", "4"], ["Octobre", "Inspection garniture", "Inspection roue", "6"]], [3, 5, 5, 3])],
        [H("Budget prévisionnel"),
         TAB("Budget pièces et main-d'œuvre", [["Poste", "Montant (MAD)"], ["Huiles et consommables", "4 800"],
                                              ["Garnitures de rechange", "18 500"], ["Main-d'œuvre externe", "12 000"]], [10, 6])],
    ]
    return Doc("plan_maintenance_preventive_pompes", "Plan de maintenance préventive pompes 2027", "v1 (2026-11)", INT, pages)


def note_cavitation():
    pages = [
        [H("Note technique NT-07 – Cavitation des pompes centrifuges"),
         P("La cavitation apparaît lorsque la pression à l'entrée de la roue descend sous la pression de vapeur du liquide. "
           "Des bulles se forment puis implosent, provoquant bruit, vibrations et érosion de la roue."),
         P("Condition à respecter : NPSH disponible ≥ NPSH requis + 0,5 m de marge."),
         FIG("Zone de fonctionnement à risque de cavitation (débit élevé)", F.courbe_hq(50, 32, "CP-50"), 13)],
        [H("Symptômes et remèdes"),
         UL(["Bruit caractéristique de gravier dans la volute.", "Fluctuations de la pression de refoulement.",
             "Vibrations large bande (voir guide de diagnostic vibratoire).", "Remèdes : augmenter le niveau de bâche, réduire le débit, "
             "nettoyer la crépine d'aspiration, vérifier l'ouverture de la vanne V-101."])],
    ]
    return Doc("note_technique_cavitation", "Note technique cavitation (scannée)", "v1 (2022-11)", INT, pages)


def seal_en():
    pages = [
        [H("Mechanical seal GM-28 / GM-38 – Installation guide"),
         P("This guide covers the installation of Fluvex single mechanical seals GM-28 (CP-50 pumps) and GM-38 (CP-80 pumps). "
           "Never run the pump dry: the seal faces would overheat within seconds."),
         TAB("Seal data", [["Item", "GM-28", "GM-38"], ["Shaft diameter", "28 mm", "38 mm"], ["Setting length", "37.5 mm", "42 mm"],
                           ["Faces", "SiC / carbon", "SiC / carbon"], ["Elastomers", "EPDM", "EPDM"]], [6, 5, 5])],
        [H("Assembly"), FIG("Cross-section of the GM-28 mechanical seal", F.garniture("GM-28")),
         UL(["Clean the shaft and the seal chamber.", "Lubricate O-rings with silicone grease only.",
             "Do not touch the lapped faces with bare hands."])],
        [H("Start-up"), UL(["Prime the pump before start-up.", "Allow a 2-hour running-in period.",
                            "A continuous leak after running-in indicates a damaged face: replace the seal (alarm P-05)."])],
    ]
    return Doc("manual_pump_seal_en", "Mechanical seal installation guide (EN)", "rev. 3 (2023-08)", ENT, pages, langue="en")


def documents():
    """Renvoie la liste (Doc, méta) de la famille pompes."""
    T = [70, 74, 76, 63, 84, 66, 72]
    V = [2.4, 5.2, 3.1, 2.0, 2.6]
    return [
        (manuel("POMPE-A-01", "manuel_pompe_a", "v1.2 (2025-03)", "proc_vidange_a_v2"),
         meta(equipement_id="POMPE-A-01", type_document="manuel", prompt="P01", remarques="voyant orange clignotant décrit p.8 ; codes p.9",
              usage_test="ambigu",
              corrections="fig 4.1 : repère 5 (bouchon de vidange) placé sur l'arbre, déplacé sous le palier comme l'indique le texte")),
        (manuel("POMPE-B-02", "manuel_pompe_b", "v2.0 (2024-09)", "fiche atelier P-VID-B (0,60 L)"),
         meta(equipement_id="POMPE-B-02", type_document="manuel", prompt="P01",
              corrections="renvoi de vidange initialement vers proc_vidange_a_v2 (pompe A) ; remplacé par la fiche atelier P-VID-B")),
        (codes_alarme(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="codes_alarme", prompt="P02",
                              remarques="même voyant orange pour P-03/P-04/P-05", usage_test="ambigu")),
        (proc_vidange_v1(), meta(equipement_id="POMPE-A-01", type_document="procedure", prompt="P04", scanne=True,
                                 usage_test="contradictoire", remarques="contredit proc_vidange_a_v2 : couple 25 vs 35 N·m, huile VG46 vs VG68")),
        (proc_vidange_v2(), meta(equipement_id="POMPE-A-01", type_document="procedure", prompt="P04", usage_test="contradictoire",
                                 remarques="version en vigueur ; couple 35 N·m p.3")),
        (proc_garniture(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="procedure", prompt="P03")),
        (proc_amorcage(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="procedure", prompt="P03")),
        (proc_alignement(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="procedure", prompt="P03")),
        (fiche_consignation(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="fiche_securite", prompt="P05")),
        (fiche_huile(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="fiche_securite", prompt="P05")),
        (schema_hydro(), meta(equipement_id="POMPE-A-01", type_document="schema", prompt="P06")),
        (schema_elec(), meta(equipement_id="POMPE-B-02", type_document="schema", prompt="P06")),
        (historique("POMPE-A-01", "historique_pompe_a", T, 80, "°C", "Température palier relevée lors des interventions (°C)"),
         meta(equipement_id="POMPE-A-01", type_document="historique", prompt="P07", remarques="cohérent avec les historiques MCP",
              corrections="relevé du 2024-11-05 à 81 °C (> seuil P-03 sans alarme enregistrée) ramené à 76 °C")),
        (historique("POMPE-B-02", "historique_pompe_b", V, 4.5, "mm/s", "Vitesse vibratoire relevée (mm/s)"),
         meta(equipement_id="POMPE-B-02", type_document="historique", prompt="P07", remarques="cohérent avec les historiques MCP")),
        (guide_vibrations(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="procedure", prompt="P08")),
        (plan_preventif(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="procedure", prompt="P08",
                                groupe_acces="responsables", remarques="réservé responsables (test d'accès)")),
        (note_cavitation(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="procedure", prompt="P08", scanne=True,
                                 remarques="document scanné pour test OCR")),
        (seal_en(), meta(equipement_id="POMPE-A-01 ; POMPE-B-02", type_document="manuel", prompt="P09", remarques="document en anglais")),
    ]


def codes_alarme():
    pages = [
        [H("Tableau des codes d'alarme – gamme Fluvex CP (CP-50 et CP-80)"),
         TAB("Codes d'alarme gamme CP", [["Code", "Libellé", "Voyant", "Action immédiate"]] +
             [[c[0], c[1], c[2], c[5]] for c in CODES_POMPES], [1.5, 4, 3.5, 8])],
        [H("Voyants et réarmement"),
         TAB("Voyants du panneau PC-2", [["Voyant", "Couleur", "État", "Signification"]] + [list(v) for v in VOYANTS_POMPES], [1.6, 1.8, 2, 11.6]),
         P("Le réarmement d'un défaut rouge (V3) se fait par appui long (3 s) sur la touche RESET, après suppression de la cause. "
           "Un avertissement orange (V2) s'acquitte automatiquement lorsque la condition disparaît.")],
    ]
    return Doc("codes_alarme_pompes", "Codes d'alarme et voyants – pompes Fluvex CP", "v1.3 (2025-01)", ENT, pages)


def images():
    """Photos du corpus (famille pompes) : (document_id, fonction de rendu, méta)."""
    from . import photos as PH
    e = EQUIPEMENTS["POMPE-A-01"]
    return [
        ("photo_panneau_pompe_a",
         lambda out: PH.photo_panneau(out, "FLUVEX", "PC-2", "POMPE-A-01",
                                      [("V1", "off", "Marche"), ("V2", "orange", "Avertissement"), ("V3", "off", "Défaut")],
                                      "P-02 ASPI", seed=11),
         meta(equipement_id="POMPE-A-01", type_document="photo", prompt="P10", titre="Panneau de commande pompe A – V2 orange",
              corrections="voyant rendu jaune (halo saturé) : teinte et halo corrigés pour un orange franc",
              elements_visuels="voyant V2 orange allumé ; afficheur P-02", version="2026-10", usage_test="ambigu",
              remarques="voyant orange proche de celui du compresseur B")),
        ("photo_panneau_pompe_b",
         lambda out: PH.photo_panneau(out, "FLUVEX", "PC-2", "POMPE-B-02",
                                      [("V1", "off", "Marche"), ("V2", "off", "Avertissement"), ("V3", "rouge", "Défaut")],
                                      "P-06 I>", seed=12, perspective=0.08),
         meta(equipement_id="POMPE-B-02", type_document="photo", prompt="P10", titre="Panneau de commande pompe B – V3 rouge",
              elements_visuels="voyant V3 rouge allumé ; afficheur P-06", version="2025-06")),
        ("photo_plaque_pompe_a",
         lambda out: PH.photo_plaque(out, ["FLUVEX  CP-50", f"N° série : {e['serie']}", f"Q = {e['debit']} m³/h   H = {e['hmt']} m",
                                           f"P = {e['puissance']}   n = {e['vitesse']} tr/min", f"Pmax = {e['pmax']} bar   Tmax = {e['tmax']} °C",
                                           f"Garniture {e['garniture']}   Huile {e['huile']}", f"Année {e['annee']}   Masse {e['masse']} kg"], seed=13),
         meta(equipement_id="POMPE-A-01", type_document="photo", prompt="P10", titre="Plaque signalétique pompe A",
              elements_visuels="plaque signalétique lisible", version="2024-03")),
    ]
