"""État d'une partie. Aucune dépendance à Tkinter ni au réseau : testable seule."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import score as bareme
from .fournisseurs import Fournisseur
from .modele import Affaire, Suspect, Verdict


class CoupImpossible(Exception):
    """Action refusée : partie finie, sélection invalide, question vide."""


@dataclass
class Partie:
    affaire: Affaire
    fournisseur: Fournisseur
    questions: int = 0
    confrontations: int = 0
    finie: bool = False
    verdict: Verdict | None = None
    historique: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    debut: float = field(default_factory=time.monotonic)

    def __post_init__(self) -> None:
        self.historique = {s.nom: [] for s in self.affaire.suspects}

    @property
    def secondes(self) -> int:
        return int(time.monotonic() - self.debut)

    @property
    def potentiel(self) -> int:
        return bareme.potentiel(self.questions, self.confrontations)

    def suspect(self, nom: str) -> Suspect:
        return self.affaire.suspect(nom)

    def _verifier(self) -> None:
        if self.finie:
            raise CoupImpossible("la partie est terminée")

    def interroger(self, nom: str, question: str) -> str:
        self._verifier()
        question = question.strip()
        if not question:
            raise CoupImpossible("question vide")
        suspect = self.suspect(nom)
        self.questions += 1
        try:
            reponse = self.fournisseur.repondre(
                self.affaire, suspect, self.historique[nom], question)
        except Exception:
            self.questions -= 1          # une panne ne se paie jamais
            raise
        self.historique[nom].append((question, reponse))
        return reponse

    def confronter(self, nom_a: str, nom_b: str) -> str:
        self._verifier()
        if nom_a == nom_b:
            raise CoupImpossible("deux suspects différents sont nécessaires")
        a, b = self.suspect(nom_a), self.suspect(nom_b)
        self.confrontations += 1
        try:
            return self.fournisseur.confronter(self.affaire, a, b)
        except Exception:
            self.confrontations -= 1
            raise

    def accuser(self, nom: str) -> Verdict:
        self._verifier()
        self.suspect(nom)
        self.finie = True
        gagne = nom == self.affaire.coupable
        self.verdict = Verdict(
            gagne=gagne,
            score=bareme.calculer(self.questions, self.confrontations, gagne),
            secondes=self.secondes,
            coupable=self.affaire.coupable)
        return self.verdict
