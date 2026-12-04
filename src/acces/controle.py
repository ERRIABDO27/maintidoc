"""Contrôle d'accès par groupe.

Le principe : les groupes de l'utilisateur sont traduits en filtre Qdrant appliqué DANS la requête
vectorielle (un élément d'un autre groupe ne peut pas apparaître dans le classement), puis revérifiés à
l'ouverture d'une page ou d'une image.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml
from qdrant_client import models


class UtilisateurInconnu(Exception):
    pass


@lru_cache
def charger_utilisateurs(chemin: str) -> dict[str, dict]:
    with open(chemin, encoding="utf-8") as f:
        return yaml.safe_load(f)["utilisateurs"]


def groupes_de(utilisateur: str, chemin: Path) -> list[str]:
    users = charger_utilisateurs(str(chemin))
    if utilisateur not in users:
        raise UtilisateurInconnu(utilisateur)
    return list(users[utilisateur]["groupes"])


def autorise(groupes_utilisateur: list[str], groupes_document: list[str]) -> bool:
    return bool(set(groupes_utilisateur) & set(groupes_document))


def filtre_groupes(groupes: list[str]) -> models.Filter:
    """Filtre Qdrant : au moins un groupe en commun. Une liste vide ne laisse rien passer."""
    if not groupes:
        groupes = ["__aucun__"]
    return models.Filter(must=[models.FieldCondition(key="groupe_acces", match=models.MatchAny(any=groupes))])
