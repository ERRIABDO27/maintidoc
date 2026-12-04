"""Référentiel unique des données fictives : équipements, voyants, codes d'alarme,
historiques. Tous les documents (et plus tard le serveur MCP) en dérivent, ce
qui garantit la cohérence des identifiants, codes et valeurs entre documents.
"""

EQUIPEMENTS = {
    "POMPE-A-01": dict(famille="pompes", marque="FLUVEX", modele="CP-50", serie="FX-CP50-21-0457", annee=2021,
                       debit=50, hmt=32, puissance="7,5 kW", vitesse=2900, pmax=6, tmax=90, huile="ISO VG 68",
                       vol_huile="0,35 L", garniture="GM-28", masse=118, site="Station de relevage – Bât. B",
                       courant="14,8 A"),
    "POMPE-B-02": dict(famille="pompes", marque="FLUVEX", modele="CP-80", serie="FX-CP80-22-0112", annee=2022,
                       debit=80, hmt=45, puissance="15 kW", vitesse=2950, pmax=8, tmax=90, huile="ISO VG 68",
                       vol_huile="0,60 L", garniture="GM-38", masse=186, site="Circuit eau glacée – Bât. C",
                       courant="28,5 A"),
    "COMP-A-01": dict(famille="compresseurs", marque="PNEUMALIS", modele="AV-15", serie="PN-AV15-20-3381",
                      annee=2020, puissance="15 kW", debit_air="2,4 m³/min", pservice=8, pmax=10,
                      huile="Pneumalis Lub-46 (ISO VG 46)", vol_huile="6 L", separateur="SEP-15",
                      filtre_air="FA-15", filtre_huile="FH-15", masse=410, site="Atelier usinage – Bât. A",
                      courant="29 A"),
    "COMP-B-02": dict(famille="compresseurs", marque="PNEUMALIS", modele="AV-30", serie="PN-AV30-23-0904",
                      annee=2023, puissance="30 kW", debit_air="5,1 m³/min", pservice=8, pmax=10,
                      huile="Pneumalis Lub-46 (ISO VG 46)", vol_huile="12 L", separateur="SEP-30",
                      filtre_air="FA-30", filtre_huile="FH-30", masse=690, site="Local compresseurs – Bât. D",
                      courant="56 A"),
}

# Voyants des panneaux. Le « orange clignotant » existe sur les deux familles avec
# des significations différentes : c'est le cas ambigu voulu pour l'évaluation.
VOYANTS_POMPES = [
    ("V1", "vert", "fixe", "Pompe en marche normale"),
    ("V1", "vert", "clignotant", "Pompe en attente (démarrage automatique sur demande de pression)"),
    ("V2", "orange", "fixe", "Avertissement : température palier > 80 °C (P-03), vibrations (P-04) ou fuite garniture (P-05) – voir afficheur"),
    ("V2", "orange", "clignotant", "Défaut d'amorçage / risque de marche à sec (P-02) : pression d'aspiration insuffisante"),
    ("V3", "rouge", "fixe", "Arrêt sur défaut : surpression (P-01) ou surintensité moteur (P-06)"),
    ("V3", "rouge", "clignotant", "Arrêt d'urgence enclenché – réarmement manuel requis"),
]
VOYANTS_COMPRESSEURS = [
    ("L1", "vert", "fixe", "Compresseur en charge (production d'air)"),
    ("L1", "vert", "clignotant", "Compresseur à vide ou en veille (redémarrage automatique)"),
    ("L2", "orange", "fixe", "Maintenance requise : filtre à air (C-03) ou séparateur (C-04) colmaté, échéance d'entretien"),
    ("L2", "orange", "clignotant", "Température de refoulement élevée ≥ 105 °C (C-01) – arrêt automatique à 110 °C"),
    ("L3", "rouge", "fixe", "Arrêt sur défaut : C-01 (≥ 110 °C), C-02, C-05 ou C-06"),
    ("L3", "rouge", "clignotant", "Arrêt d'urgence enclenché – réarmement manuel requis"),
]

CODES_POMPES = [
    ("P-01", "Surpression au refoulement", "V3 rouge fixe", "Pression PT-102 > pression max. pendant 30 s",
     "Vanne de refoulement V-103 fermée ou obstruée ; clapet CA-102 bloqué",
     "Consigner, vérifier l'ouverture de V-103 et l'état du clapet, réarmer"),
    ("P-02", "Défaut d'amorçage / marche à sec", "V2 orange clignotant",
     "Pression d'aspiration < 0,2 bar ou niveau bâche bas (LSL-100)",
     "Niveau bâche insuffisant, vanne V-101 fermée, prise d'air à l'aspiration",
     "Arrêter la pompe, rétablir le niveau, purger le corps de pompe (procédure d'amorçage)"),
    ("P-03", "Température palier élevée", "V2 orange fixe", "TT-103 > 80 °C (arrêt à 95 °C)",
     "Niveau d'huile bas, huile dégradée, roulement usé",
     "Contrôler le niveau d'huile, effectuer la vidange du palier, contrôler les roulements"),
    ("P-04", "Vibrations excessives", "V2 orange fixe", "Vitesse efficace > 4,5 mm/s",
     "Désalignement, balourd de roue, roulement défectueux, cavitation",
     "Mesure vibratoire, contrôle d'alignement, inspection roue et roulements"),
    ("P-05", "Fuite garniture mécanique", "V2 orange fixe", "Détecteur de fuite LS-105 actif",
     "Usure des faces de la garniture, marche à sec antérieure",
     "Planifier le remplacement de la garniture mécanique"),
    ("P-06", "Surintensité moteur", "V3 rouge fixe", "Courant > 1,15 × In pendant 5 s",
     "Blocage mécanique, roue obstruée, défaut d'isolement",
     "Consigner, vérifier la rotation libre, mesurer l'isolement du moteur"),
]
CODES_COMPRESSEURS = [
    ("C-01", "Température de refoulement élevée", "L2 orange clignotant (≥ 105 °C) puis L3 rouge (≥ 110 °C)",
     "Sonde TT-201 en sortie de bloc vis",
     "Niveau d'huile bas, refroidisseur encrassé, ambiance > 40 °C, thermostat bloqué",
     "Contrôler le niveau d'huile, nettoyer le refroidisseur, vérifier la ventilation du local"),
    ("C-02", "Pression d'huile basse", "L3 rouge fixe", "Pression d'injection < 1,5 bar",
     "Filtre à huile colmaté, fuite d'huile, niveau très bas",
     "Consigner, remplacer le filtre à huile, rechercher les fuites"),
    ("C-03", "Filtre à air colmaté", "L2 orange fixe", "Δp filtre à air > 50 mbar",
     "Encrassement normal, environnement poussiéreux",
     "Remplacer la cartouche de filtre à air"),
    ("C-04", "Séparateur colmaté", "L2 orange fixe", "Δp séparateur > 1 bar",
     "Cartouche séparatrice saturée, huile dégradée",
     "Purger le séparateur ; si l'alarme persiste, remplacer la cartouche séparatrice"),
    ("C-05", "Surintensité moteur", "L3 rouge fixe", "Courant > 1,1 × In pendant 5 s",
     "Pression réseau trop haute, défaut mécanique du bloc vis",
     "Consigner, vérifier la pression de consigne et la rotation du bloc vis"),
    ("C-06", "Sens de rotation incorrect", "L3 rouge fixe", "Détection à la mise sous tension",
     "Inversion de phases après intervention électrique",
     "Faire inverser deux phases par un électricien habilité"),
]

# Historiques d'interventions (anonymisés : techniciens identifiés par un code).
HISTORIQUES = {
    "POMPE-A-01": [
        ("2024-03-12", "OT-24-0311", "Préventive", "Vidange huile palier (ISO VG 68), contrôle alignement", "T-04", "1,5 h"),
        ("2024-07-29", "OT-24-0788", "Corrective", "Alarme P-02 : niveau bâche bas, réamorçage de la pompe", "T-11", "1 h"),
        ("2024-11-05", "OT-24-1190", "Corrective", "Alarme P-05 : remplacement garniture mécanique GM-28", "T-04", "4 h"),
        ("2025-03-18", "OT-25-0302", "Préventive", "Vidange palier, couple bouchon 35 N·m (procédure v2)", "T-07", "1,5 h"),
        ("2025-09-02", "OT-25-0921", "Corrective", "Voyant orange fixe, P-03 à 84 °C : huile noircie, vidange anticipée", "T-11", "2 h"),
        ("2026-02-16", "OT-26-0144", "Préventive", "Mesure vibratoire 2,1 mm/s, RAS", "T-07", "0,5 h"),
        ("2026-10-21", "OT-26-1037", "Corrective", "V2 orange clignotant (P-02) : vanne V-101 partiellement fermée, rouverte", "T-04", "0,5 h"),
    ],
    "POMPE-B-02": [
        ("2024-05-06", "OT-24-0502", "Préventive", "Vidange palier 0,60 L, contrôle garniture", "T-07", "2 h"),
        ("2025-01-14", "OT-25-0045", "Corrective", "Alarme P-04 : vibrations 5,2 mm/s, réalignement accouplement", "T-11", "3 h"),
        ("2025-06-23", "OT-25-0610", "Corrective", "Alarme P-06 : surintensité, roue obstruée par un corps étranger", "T-04", "5 h"),
        ("2026-04-08", "OT-26-0391", "Préventive", "Vidange palier, remplacement roulement côté accouplement", "T-07", "4 h"),
        ("2026-11-12", "OT-26-1102", "Corrective", "V3 rouge fixe, P-01 : clapet CA-102 grippé, nettoyé", "T-11", "2 h"),
    ],
    "COMP-A-01": [
        ("2024-02-20", "OT-24-0187", "Préventive", "Entretien 2000 h : filtre à air FA-15, filtre à huile FH-15", "T-02", "2 h"),
        ("2024-08-14", "OT-24-0866", "Corrective", "L2 orange clignotant, C-01 à 106 °C : refroidisseur encrassé, nettoyé", "T-09", "3 h"),
        ("2025-04-03", "OT-25-0377", "Préventive", "Vidange huile 6 L Lub-46, remplacement séparateur SEP-15", "T-02", "4 h"),
        ("2025-12-10", "OT-25-1244", "Corrective", "L2 orange fixe, C-03 : filtre à air colmaté (Δp 58 mbar), remplacé", "T-09", "1 h"),
        ("2026-09-15", "OT-26-0950", "Préventive", "Entretien 4000 h selon procédure filtre v2", "T-02", "2 h"),
    ],
    "COMP-B-02": [
        ("2024-06-11", "OT-24-0633", "Mise en service", "C-06 sens de rotation inversé, phases corrigées", "T-09", "1 h"),
        ("2025-02-25", "OT-25-0208", "Corrective", "L2 orange fixe, C-04 : Δp séparateur 1,2 bar, purge effectuée", "T-02", "1,5 h"),
        ("2025-07-30", "OT-25-0799", "Corrective", "L2 orange clignotant, C-01 à 107 °C : niveau huile bas, appoint 2 L", "T-09", "1 h"),
        ("2026-01-19", "OT-26-0061", "Préventive", "Vidange 12 L, remplacement séparateur SEP-30, filtre FH-30", "T-02", "5 h"),
        ("2026-11-03", "OT-26-1088", "Corrective", "L3 rouge fixe, C-02 : filtre à huile colmaté, remplacé", "T-09", "2 h"),
    ],
}
