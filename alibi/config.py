"""Configuration lue depuis l'environnement. Aucune clé dans le code.

Un fichier `.env` à la racine du projet est lu s'il existe, sans jamais écraser
une variable déjà définie dans l'environnement.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_ENV = RACINE / ".env"


def _charger_env(chemin: Path = FICHIER_ENV) -> None:
    """Lit `CLE=valeur` ligne à ligne. Silencieux si le fichier manque."""
    try:
        lignes = chemin.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for ligne in lignes:
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, _, valeur = ligne.partition("=")
        cle = cle.strip()
        valeur = valeur.strip().strip('"').strip("'")
        if cle and cle not in os.environ:
            os.environ[cle] = valeur


@dataclass(frozen=True, slots=True)
class Config:
    cle: str
    url: str
    modele: str
    timeout: int = 180
    essais: int = 3
    mode_json: str = "schema"          # schema | object | aucun

    @classmethod
    def depuis_env(cls) -> "Config":
        _charger_env()
        return cls(
            cle=os.environ.get("ALIBI_CLE", "").strip(),
            url=os.environ.get("ALIBI_URL", "https://api.zaino-ai.com/v1").rstrip("/"),
            modele=os.environ.get("ALIBI_MODELE", "claude-smart"),
            timeout=int(os.environ.get("ALIBI_TIMEOUT", "180")),
            mode_json=os.environ.get("ALIBI_JSON", "schema"),
        )

    @property
    def utilisable(self) -> bool:
        return bool(self.cle and self.url)
