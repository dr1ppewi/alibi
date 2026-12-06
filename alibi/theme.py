"""Jetons de design. Aucune couleur ni police en dur ailleurs dans la vue.

Direction : « le procès-verbal » — papier, copie carbone, machine à écrire,
fiches cartonnées, tampon rouge. Voir maquette/PROMPTS.md.
"""
from __future__ import annotations

import tkinter.font as tkfont
from dataclasses import dataclass
from pathlib import Path

from .config import RACINE

DOSSIER_POLICES = RACINE / "assets" / "polices"
DOSSIER_PORTRAITS = RACINE / "assets" / "portraits"

# ---------- couleurs ----------
PAPIER = "#E6E4DC"
COPIE = "#DCE0DE"
ENCRE = "#191D1C"
CARBONE = "#2B4A63"
TAMPON = "#A02B22"
MACHINE = "#6A7568"
KRAFT = "#8B7546"

FILET = "#C4C2B8"          # filet fin
FILET_FORT = "#8E8C82"     # filet fort
PAPIER_CLAIR = "#F2EFE6"   # texte sur fond encre

# ---------- métriques ----------
LARGEUR_MIN = 880
HAUTEUR_MIN = 540
LARGEUR_DEFAUT = 1100
HAUTEUR_DEFAUT = 800


def rendre_dpi_aware() -> None:
    """Déclare le processus conscient du DPI, avant toute création de fenêtre.

    Sans cela, Windows étire la fenêtre de 133 % sur un écran à 125–150 % :
    le texte est flou et la fenêtre déborde de l'écran. À appeler une seule
    fois, au tout début de `commande_jouer`.
    """
    try:
        import ctypes
        # 2 = PROCESS_PER_MONITOR_DPI_AWARE (Windows 8.1+)
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def geometrie(racine) -> str:
    """Taille de fenêtre qui tient sur l'écran, une fois le DPI géré."""
    largeur = min(LARGEUR_DEFAUT, racine.winfo_screenwidth() - 60)
    hauteur = min(HAUTEUR_DEFAUT, racine.winfo_screenheight() - 120)
    return f"{int(max(LARGEUR_MIN, largeur))}x{int(max(HAUTEUR_MIN, hauteur))}"

COLONNE_GAUCHE = 326
GOUTTIERE = 104            # colonne d'auteur dans la transcription
MARGE = 26

# ---------- polices ----------
# Chaînes de repli : Archivo Narrow et Courier Prime ne sont pas garanties.
FAMILLES_TITRE = ("Archivo Narrow", "Arial Narrow", "Segoe UI", "Helvetica")
FAMILLES_MONO = ("Courier Prime", "Courier New", "Consolas", "Courier")


@dataclass(frozen=True)
class Polices:
    titre: tuple
    etiquette: tuple
    nom: tuple
    role: tuple
    corps: tuple
    chiffre: tuple
    bouton: tuple
    petit: tuple


def _charger_polices_personnalisees() -> None:
    """Charge les .ttf de assets/polices/ si présents. Silencieux sinon."""
    if not DOSSIER_POLICES.is_dir():
        return
    try:
        import ctypes
        for fichier in DOSSIER_POLICES.glob("*.ttf"):
            ctypes.windll.gdi32.AddFontResourceExW(str(fichier), 0x10, 0)
    except Exception:
        pass


def polices(racine) -> Polices:
    """Construit les polices une fois la racine Tk créée."""
    _charger_polices_personnalisees()
    disponibles = set(tkfont.families(racine))

    def choisir(candidats, taille, graisse="normal"):
        famille = next((f for f in candidats if f in disponibles), candidats[-1])
        return (famille, taille, graisse)

    return Polices(
        titre=choisir(FAMILLES_TITRE, 22, "bold"),
        etiquette=choisir(FAMILLES_TITRE, 9),
        nom=choisir(FAMILLES_TITRE, 12, "bold"),
        role=choisir(FAMILLES_TITRE, 10),
        corps=choisir(FAMILLES_MONO, 12),
        chiffre=choisir(FAMILLES_MONO, 16, "bold"),
        bouton=choisir(FAMILLES_TITRE, 10, "bold"),
        petit=choisir(FAMILLES_MONO, 9),
    )


def portrait(nom: str) -> Path | None:
    """Chemin d'un portrait s'il existe. L'interface dégrade sinon."""
    for extension in (".png", ".gif", ".jpg"):
        chemin = DOSSIER_PORTRAITS / f"{nom}{extension}"
        if chemin.is_file():
            return chemin
    return None
