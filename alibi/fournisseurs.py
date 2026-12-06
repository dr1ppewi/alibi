"""Deux implémentations du même contrat : cloud et archives.

C'est le point clé de l'architecture : le moteur ne sait pas d'où vient la
réponse. Le repli hors ligne n'est pas un branchement, c'est un objet.
"""
from __future__ import annotations

import json
import random
import re
from typing import Protocol

from . import prompts
from .archives import repondre_archive
from .llm import SCHEMA_AFFAIRE, ClientLLM
from .modele import Affaire, AffaireInvalide, Suspect


class Fournisseur(Protocol):
    nom: str

    def generer_affaire(self, graine: int) -> Affaire: ...
    def repondre(self, affaire: Affaire, suspect: Suspect,
                 historique: list[tuple[str, str]], question: str) -> str: ...
    def confronter(self, affaire: Affaire, a: Suspect, b: Suspect) -> str: ...


def _equilibrer(texte: str) -> str:
    """Referme guillemets, accolades et crochets laissés ouverts par une coupure."""
    pile: list[str] = []
    dans_chaine = False
    echappe = False
    for caractere in texte:
        if echappe:
            echappe = False
            continue
        if caractere == "\\":
            echappe = True
        elif caractere == '"':
            dans_chaine = not dans_chaine
        elif not dans_chaine:
            if caractere in "{[":
                pile.append(caractere)
            elif caractere in "}]" and pile:
                pile.pop()
    if dans_chaine:
        texte += '"'
    fermetures = {"{": "}", "[": "]"}
    return texte + "".join(fermetures[c] for c in reversed(pile))


def extraire_json(texte: str) -> dict:
    """Récupère un objet JSON même noyé dans du texte, même tronqué.

    Trois tentatives, de la plus stricte à la plus indulgente : le texte tel
    quel, le premier bloc `{…}` équilibré, puis ce bloc refermé de force.
    """
    if not isinstance(texte, str) or not texte.strip():
        raise AffaireInvalide("réponse vide")

    brut = texte.strip()
    if brut.startswith("```"):                       # bloc markdown
        brut = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", brut).strip()

    for candidat in (brut,):
        try:
            return json.loads(candidat)
        except ValueError:
            pass

    debut = brut.find("{")
    if debut < 0:
        raise AffaireInvalide("aucun objet JSON dans la réponse")

    # premier bloc équilibré
    profondeur = 0
    dans_chaine = False
    echappe = False
    for i, caractere in enumerate(brut[debut:], start=debut):
        if echappe:
            echappe = False
            continue
        if caractere == "\\":
            echappe = True
        elif caractere == '"':
            dans_chaine = not dans_chaine
        elif not dans_chaine:
            if caractere == "{":
                profondeur += 1
            elif caractere == "}":
                profondeur -= 1
                if profondeur == 0:
                    try:
                        return json.loads(brut[debut:i + 1])
                    except ValueError:
                        break

    # réponse tronquée : on referme, puis on retire la dernière paire incomplète
    # en reculant de virgule en virgule (une clé sans valeur, par exemple).
    morceau = brut[debut:]
    for tentative in _reparations(morceau):
        try:
            return json.loads(tentative)
        except ValueError:
            continue
    raise AffaireInvalide("JSON illisible")


def _reparations(morceau: str):
    """Génère des variantes refermées, de la plus longue à la plus courte."""
    yield _equilibrer(morceau)
    # positions des virgules hors chaîne, de la fin vers le début
    virgules = []
    dans_chaine = False
    echappe = False
    for i, caractere in enumerate(morceau):
        if echappe:
            echappe = False
        elif caractere == "\\":
            echappe = True
        elif caractere == '"':
            dans_chaine = not dans_chaine
        elif caractere == "," and not dans_chaine:
            virgules.append(i)
    for position in reversed(virgules[-12:]):
        yield _equilibrer(morceau[:position])


class FournisseurCloud:
    nom = "cloud"

    def __init__(self, client: ClientLLM):
        self.client = client

    def generer_affaire(self, graine: int) -> Affaire:
        """Une affaire complète fait 2 500 à 3 500 caractères : 900 jetons la
        coupent en plein milieu. On demande 1 400 et on retente une fois si le
        JSON revient illisible — c'est le mode d'échec le plus fréquent."""
        derniere: Exception | None = None
        for tentative in range(2):
            texte = self.client.chat(prompts.messages_affaire(graine + tentative),
                                     temperature=0.95, max_tokens=1400,
                                     schema=SCHEMA_AFFAIRE)
            try:
                return Affaire.depuis_dict(extraire_json(texte))
            except AffaireInvalide as erreur:
                derniere = erreur
        raise AffaireInvalide(f"deux générations invalides : {derniere}")

    def repondre(self, affaire, suspect, historique, question) -> str:
        return self.client.chat(
            prompts.messages_suspect(affaire, suspect, historique, question),
            temperature=0.6, max_tokens=220).strip()

    def confronter(self, affaire, a, b) -> str:
        return self.client.chat(prompts.messages_confrontation(affaire, a, b),
                                temperature=0.8, max_tokens=400).strip()


class FournisseurArchive:
    nom = "archive"

    def __init__(self, affaires: list[Affaire], graine: int | None = None):
        if not affaires:
            raise ValueError("aucune affaire d'archive")
        self.affaires = affaires
        self.hasard = random.Random(graine)

    def generer_affaire(self, graine: int) -> Affaire:
        return self.hasard.choice(self.affaires)

    def repondre(self, affaire, suspect, historique, question) -> str:
        return repondre_archive(suspect, question)

    def confronter(self, affaire, a, b) -> str:
        coupable = affaire.coupable
        if coupable in (a.nom, b.nom):
            autre = b if coupable == a.nom else a
            return (f"{autre.nom}: Tu disais ne pas être passé par là, pourtant…\n"
                    f"{coupable}: J'ai dit ce que j'avais à dire. Ça ne prouve rien.\n"
                    f"{autre.nom}: Alors pourquoi ta version change dès qu'on gratte ?")
        return (f"{a.nom}: Ce n'est pas ce que j'ai vu.\n"
                f"{b.nom}: Tu m'as mal compris.\n"
                f"{a.nom}: Possible. On était tous les deux fatigués.")
