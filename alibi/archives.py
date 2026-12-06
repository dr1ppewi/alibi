"""Repli hors ligne : lecture/écriture des affaires et réponses par mots-clés."""
from __future__ import annotations

import json
import os
import random
import re
import tempfile
from dataclasses import asdict
from pathlib import Path

from .config import RACINE
from .modele import Affaire, AffaireInvalide, Suspect

# Ancrés sur le paquet, jamais sur le répertoire courant : le jeu doit démarrer
# depuis n'importe quel dossier. Deux emplacements possibles : à côté du paquet
# (dépôt source) ou dedans (installation via pip).
_DANS_PAQUET = Path(__file__).resolve().parent / "affaires_demo.json"
FICHIER = _DANS_PAQUET if _DANS_PAQUET.is_file() else RACINE / "affaires_demo.json"

DEFLEXIONS = ("Je ne vois pas de quoi vous parlez.",
              "Vous perdez votre temps, inspecteur.",
              "Posez-moi une vraie question et je répondrai.",
              "Ça ne me revient pas.",
              "J'ai déjà tout dit à vos collègues.")

MOTS_VIDES = frozenset("""
dans avec pour cette nuit vous votre nous mais elle ils elles était étaient avez voir
fait très bien tout tous toute plus moins alors donc quand comme aussi sans sous vers
chez leur leurs dont quoi quel quelle peux peut dire savoir question inspecteur
detective détective policier monsieur madame vraiment pensez croyez expliquez racontez
""".split())


def mots_cles(texte: str) -> set[str]:
    return {m for m in re.findall(r"[a-zàâäçéèêëîïôöùûüÿœæ]{4,}", texte.lower())
            if m not in MOTS_VIDES}


def repondre_archive(suspect: Suspect, question: str) -> str:
    q = mots_cles(question)
    for champ, intro in (("sait", "Puisque vous insistez… "),
                         ("alibi", "Cette nuit, "),
                         ("secret", "Ça ne regarde personne, mais… ")):
        if len(q & mots_cles(getattr(suspect, champ))) >= 2:
            return intro + getattr(suspect, champ)
    return random.choice(DEFLEXIONS)


def charger(chemin: Path = FICHIER) -> list[Affaire]:
    try:
        brut = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    affaires = []
    for element in brut if isinstance(brut, list) else []:
        try:
            affaires.append(Affaire.depuis_dict(element))
        except AffaireInvalide:
            continue
    return affaires


def ecrire_atomique(chemin: Path, texte: str) -> None:
    """Écrit dans un fichier temporaire puis remplace : une coupure ne laisse
    jamais un JSON tronqué à la place du fichier d'origine."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    descripteur, temporaire = tempfile.mkstemp(dir=chemin.parent, suffix=".tmp")
    try:
        with os.fdopen(descripteur, "w", encoding="utf-8") as flux:
            flux.write(texte)
            flux.flush()
            os.fsync(flux.fileno())
        os.replace(temporaire, chemin)
    except BaseException:
        try:
            os.unlink(temporaire)
        except OSError:
            pass
        raise


def enregistrer(affaires: list[Affaire], chemin: Path = FICHIER) -> None:
    donnees = [{**{c: getattr(a, c) for c in
                   ("titre", "lieu", "victime", "heure", "resume", "coupable")},
                "suspects": [asdict(s) for s in a.suspects]} for a in affaires]
    ecrire_atomique(chemin, json.dumps(donnees, ensure_ascii=False, indent=1))
