"""Dix meilleures parties, triées par score puis par durée."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .archives import ecrire_atomique
from .config import RACINE
from .modele import Verdict

# Ancrés sur le paquet : le palmarès survit au changement de répertoire.
FICHIER = RACINE / "palmares.json"
TAILLE = 10
CHAMPS = ("score", "gagne", "secondes", "titre", "date")


def _valide(entree: object) -> bool:
    """Un fichier édité à la main ne doit pas faire planter le tri."""
    if not isinstance(entree, dict) or not all(c in entree for c in CHAMPS):
        return False
    return (isinstance(entree["score"], int) and not isinstance(entree["score"], bool)
            and isinstance(entree["secondes"], int) and not isinstance(entree["secondes"], bool)
            and isinstance(entree["gagne"], bool)
            and isinstance(entree["titre"], str)
            and isinstance(entree["date"], str))


def lire(chemin: Path | None = None) -> list[dict]:
    """Les dix meilleures entrées. `chemin=None` → le fichier du joueur.

    La valeur par défaut est résolue à l'appel, pas à la définition : sinon
    `FICHIER` est figé dans la signature et un test ne peut pas le rediriger
    vers un fichier temporaire — il écrirait dans les données du joueur.
    """
    chemin = FICHIER if chemin is None else chemin
    try:
        entrees = json.loads(Path(chemin).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    if not isinstance(entrees, list):
        return []
    propres = [e for e in entrees if _valide(e)]
    propres.sort(key=lambda e: (-e["score"], e["secondes"]))
    return propres[:TAILLE]


def enregistrer(verdict: Verdict, titre: str,
                chemin: Path | None = None) -> list[dict]:
    """Ajoute une partie et renvoie le classement à jour."""
    chemin = FICHIER if chemin is None else chemin
    entrees = lire(chemin)
    entrees.append({"score": verdict.score, "gagne": verdict.gagne,
                    "secondes": verdict.secondes, "titre": titre,
                    "date": datetime.now().strftime("%Y-%m-%d %H:%M")})
    entrees.sort(key=lambda e: (-e["score"], e["secondes"]))
    entrees = entrees[:TAILLE]
    try:
        ecrire_atomique(chemin, json.dumps(entrees, ensure_ascii=False, indent=1))
    except OSError:
        pass
    return entrees
