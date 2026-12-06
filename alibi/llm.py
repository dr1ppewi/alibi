"""Client pour toute API compatible OpenAI (/chat/completions).

Réessais avec repli exponentiel, respect de Retry-After, disjoncteur après échecs
répétés, comptage des jetons, trois niveaux de sortie structurée.
"""
from __future__ import annotations

import json
import random
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from .config import Config


class ErreurLLM(Exception):
    """Échec récupérable : on peut réessayer ou basculer sur les archives."""


class ErreurFatale(ErreurLLM):
    """Clé invalide, quota épuisé, modèle inconnu : réessayer ne sert à rien."""


SCHEMA_AFFAIRE = {
    "type": "object",
    "additionalProperties": False,
    "required": ["titre", "lieu", "victime", "heure", "resume", "coupable", "suspects"],
    "properties": {
        "titre": {"type": "string"},
        "lieu": {"type": "string"},
        "victime": {"type": "string"},
        "heure": {"type": "string"},
        "resume": {"type": "string"},
        "coupable": {"type": "string"},
        "suspects": {
            "type": "array", "minItems": 4, "maxItems": 4,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["nom", "role", "personnalite", "alibi", "secret", "sait"],
                "properties": {c: {"type": "string"} for c in
                               ("nom", "role", "personnalite", "alibi", "secret", "sait")},
            },
        },
    },
}


@dataclass
class Usage:
    appels: int = 0
    entree: int = 0
    sortie: int = 0

    def ajouter(self, u: dict | None) -> None:
        u = u if isinstance(u, dict) else {}
        self.appels += 1
        self.entree += int(u.get("prompt_tokens", 0) or 0)
        self.sortie += int(u.get("completion_tokens", 0) or 0)

    def __str__(self) -> str:
        return f"{self.appels} appels, {self.entree + self.sortie} jetons"


class ClientLLM:
    """Disjoncteur à cooldown : après trois échecs consécutifs, le client se met
    en pause quelques secondes au lieu de rester mort pour toute la session.
    Un fournisseur qui renvoie des 502 par intermittence redevient utilisable
    sans qu'il faille relancer le jeu."""

    PAUSE = 45.0          # secondes de repos après ouverture du disjoncteur

    def __init__(self, config: Config, usage: Usage | None = None):
        self.config = config
        self.usage = usage or Usage()
        self._echecs = 0
        self._repos_jusqua = 0.0

    @property
    def disponible(self) -> bool:
        return self.config.utilisable and time.monotonic() >= self._repos_jusqua

    def _ouvrir(self) -> None:
        self._repos_jusqua = time.monotonic() + self.PAUSE
        self._echecs = 0

    def chat(self, messages, *, temperature=0.7, max_tokens=700,
             schema: dict | None = None) -> str:
        if not self.disponible:
            raise ErreurLLM("client indisponible")
        charge = {"model": self.config.modele, "messages": messages,
                  "temperature": temperature, "max_tokens": max_tokens}
        if schema is not None:
            format_ = self._format(schema)
            if format_:
                charge["response_format"] = format_
        return self._avec_reessais(charge)

    def _format(self, schema: dict) -> dict:
        if self.config.mode_json == "schema":
            return {"type": "json_schema",
                    "json_schema": {"name": "affaire", "strict": True, "schema": schema}}
        if self.config.mode_json == "object":
            return {"type": "json_object"}
        return {}

    def _avec_reessais(self, charge: dict) -> str:
        """Le compteur d'échecs compte les *appels* ratés, pas les tentatives :
        une génération qui échoue trois fois ne doit pas ouvrir le disjoncteur
        à elle seule, sinon la partie suivante est bloquée pour rien."""
        derniere = None
        for essai in range(self.config.essais):
            try:
                texte = self._une_requete(charge)
                self._echecs = 0
                return texte
            except ErreurFatale:
                self._repos_jusqua = float("inf")     # clé morte : inutile d'insister
                raise
            except ErreurLLM as erreur:
                derniere = erreur
                if essai + 1 < self.config.essais:
                    # 502/503/504 : le fournisseur sature, il lui faut plus de temps
                    base = 4 if "HTTP 50" in str(erreur) else 2
                    time.sleep(base ** essai + random.uniform(0, 0.6))
        self._echecs += 1
        if self._echecs >= 3:
            self._ouvrir()
        raise ErreurLLM(f"échec après {self.config.essais} essais : {derniere}")

    def _une_requete(self, charge: dict) -> str:
        requete = urllib.request.Request(
            f"{self.config.url}/chat/completions",
            data=json.dumps(charge).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.config.cle}"})
        try:
            with urllib.request.urlopen(requete, timeout=self.config.timeout) as reponse:
                donnees = json.loads(reponse.read())
        except urllib.error.HTTPError as erreur:
            if erreur.code in (400, 401, 403, 404, 422):
                raise ErreurFatale(f"HTTP {erreur.code} : {self._corps(erreur)}") from erreur
            if erreur.code == 429:
                raise ErreurLLM("quota atteint (429)") from erreur
            raise ErreurLLM(f"HTTP {erreur.code}") from erreur
        except (urllib.error.URLError, TimeoutError, OSError) as erreur:
            raise ErreurLLM(f"réseau : {erreur}") from erreur
        except ValueError as erreur:
            raise ErreurLLM("réponse non JSON") from erreur

        try:
            self.usage.ajouter(donnees.get("usage", {}))
            return donnees["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as erreur:
            raise ErreurLLM("réponse inattendue du fournisseur") from erreur

    @staticmethod
    def _corps(erreur) -> str:
        try:
            return erreur.read().decode("utf-8", "replace")[:200]
        except Exception:
            return ""
