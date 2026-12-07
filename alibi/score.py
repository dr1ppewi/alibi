"""Barème. Isolé pour être réglé et testé sans toucher au jeu."""
from __future__ import annotations

BASE = 1000
COUT_QUESTION = 40
COUT_CONFRONTATION = 100
BONUS_VICTOIRE = 300


def calculer(questions: int, confrontations: int, gagne: bool) -> int:
    """Score final, jamais négatif."""
    if questions < 0 or confrontations < 0:
        raise ValueError("compteurs négatifs")
    brut = BASE - COUT_QUESTION * questions - COUT_CONFRONTATION * confrontations
    return max(0, brut + (BONUS_VICTOIRE if gagne else 0))


def potentiel(questions: int, confrontations: int) -> int:
    """Score encore atteignable, affiché en direct.

    Il inclut le bonus de victoire : c'est le plafond, pas le plancher. Sans
    lui, le bandeau annonçait « POTENTIEL 860 » et le verdict « score final
    1160 » — le joueur dépassait un maximum qu'on venait de lui montrer.
    """
    return max(0, BASE + BONUS_VICTOIRE
               - COUT_QUESTION * questions - COUT_CONFRONTATION * confrontations)
