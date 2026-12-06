"""Modèle du domaine. Aucune dépendance externe, validation à la construction."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

CHAMPS_SUSPECT = ("nom", "role", "personnalite", "alibi", "secret", "sait")
CHAMPS_AFFAIRE = ("titre", "lieu", "victime", "heure", "resume", "coupable")


class AffaireInvalide(ValueError):
    """Le JSON reçu ne décrit pas une affaire jouable."""


def _texte(d: dict, cle: str, ou: str) -> str:
    valeur = d.get(cle)
    if not isinstance(valeur, str) or not valeur.strip():
        raise AffaireInvalide(f"{ou}.{cle} : chaîne non vide attendue")
    return valeur.strip()


@dataclass(frozen=True, slots=True)
class Suspect:
    nom: str
    role: str
    personnalite: str
    alibi: str
    secret: str
    sait: str

    @classmethod
    def depuis_dict(cls, d: Any) -> "Suspect":
        if not isinstance(d, dict):
            raise AffaireInvalide("suspect : objet attendu")
        return cls(**{c: _texte(d, c, "suspect") for c in CHAMPS_SUSPECT})


@dataclass(frozen=True, slots=True)
class Affaire:
    titre: str
    lieu: str
    victime: str
    heure: str
    resume: str
    coupable: str
    suspects: tuple[Suspect, ...]

    @classmethod
    def depuis_dict(cls, d: Any) -> "Affaire":
        if not isinstance(d, dict):
            raise AffaireInvalide("affaire : objet attendu")
        simples = {c: _texte(d, c, "affaire") for c in CHAMPS_AFFAIRE}
        brut = d.get("suspects")
        if not isinstance(brut, list) or len(brut) != 4:
            raise AffaireInvalide("affaire.suspects : 4 suspects attendus")
        suspects = tuple(Suspect.depuis_dict(s) for s in brut)
        noms = {s.nom for s in suspects}
        if len(noms) != 4:
            raise AffaireInvalide("noms de suspects non distincts")
        if simples["coupable"] not in noms:
            raise AffaireInvalide("le coupable n'est pas l'un des quatre suspects")
        return cls(suspects=suspects, **simples)

    def suspect(self, nom: str) -> Suspect:
        for s in self.suspects:
            if s.nom == nom:
                return s
        raise KeyError(nom)


@dataclass(frozen=True, slots=True)
class Verdict:
    gagne: bool
    score: int
    secondes: int
    coupable: str
