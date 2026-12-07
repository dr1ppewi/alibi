"""Jetons de design. Aucune couleur ni police en dur ailleurs dans la vue.

Direction : « le procès-verbal » — papier, copie carbone, machine à écrire,
fiches cartonnées, tampon rouge. Voir maquette/PROMPTS.md.

Les couleurs sont échantillonnées sur les assets livrés (assets/), pas choisies
à l'aveugle : le papier des textures fait #E1CDB6, le carbone #C5C2BA, le kraft
de la chemise #C0996E, le rouge du tampon #AB4837.
"""
from __future__ import annotations

import tkinter.font as tkfont
from dataclasses import dataclass
from pathlib import Path

from .config import RACINE

ASSETS = RACINE / "assets"
DOSSIER_POLICES = ASSETS / "polices"
DOSSIER_PORTRAITS = ASSETS / "portraits"
DOSSIER_ICONES = ASSETS / "icones"
DOSSIER_AMBIANCES = ASSETS / "ambiances"
DOSSIER_TEXTURES = ASSETS / "textures"
DOSSIER_LOGO = ASSETS / "logo"
DOSSIER_UI = ASSETS / "ui"

# ---------- couleurs ----------
PAPIER = "#E1CDB6"          # papier dossier, échantillonné sur la texture
COPIE = "#C5C2BA"           # copie carbone
COPIE_CLAIR = "#D2CFC8"
ENCRE = "#23211E"           # encre d'imprimerie
CARBONE = "#2B4A63"         # bleu carbone : la voix du joueur
TAMPON = "#AB4837"          # rouge du tampon AFFAIRE CLASSÉE
# Le rouge du tampon ne passe pas 4,5:1 sur la copie carbone (3,18:1) : il
# reste réservé aux aplats et aux filets, où le seuil est de 3:1. Le texte du
# verdict, lui, prend cette variante assombrie (4,54:1 sur la copie).
TAMPON_FONCE = "#85382B"
# #6E6459, échantillonné sur les métadonnées des assets, ne fait que 3,25:1
# sur la copie carbone — sous le seuil de 4,5:1 pour du texte de 9 px. Assombri
# juste assez pour passer sur les trois fonds (copie 4,59, papier 5,29).
MACHINE = "#564E45"
KRAFT = "#BE9467"           # chemise en kraft

FILET = "#C0AE97"           # filet fin sur papier
# #8A7A66 ne faisait que 2,33:1 sur la copie : le contour d'une fiche, seul à
# la délimiter du fond, doit atteindre 3:1 (WCAG 1.4.11).
FILET_FORT = "#756753"
FILET_DOUX = "#BDBAB2"      # filet fin sur copie carbone
MARGE_ROUGE = "#A86252"     # marge rouge de la feuille de copie
# Graduation éteinte du compteur de questions. #C0AE97 (FILET) ne faisait que
# 1,40:1 sur l'étiquette de papier : on ne distinguait pas « 0 question » d'une
# fiche sans compteur. #9C8E79 montait à 2,07:1 — encore sous le seuil de 3:1
# d'un élément d'interface (WCAG 1.4.11), et le trait éteint disparaissait.
# #7E7160 fait 3,08:1 sur le papier ; le trait allumé reste le bleu carbone,
# nettement plus sombre et d'une autre teinte.
JAUGE_ETEINTE = "#7E7160"
SUR_ENCRE = "#EFE2D0"       # texte sur fond encre
SUR_KRAFT = "#3B3229"       # libellés sur la bande kraft

# Repli quand un asset manque : le jeu doit rester lisible sans rien.
PLACEHOLDER = "#CFC4B2"
PLACEHOLDER_TRAIT = "#B8AC98"
PLACEHOLDER_FORME = "#A99C88"

# ---------- métriques ----------
LARGEUR_MIN = 900
HAUTEUR_MIN = 660
LARGEUR_DEFAUT = 1120
HAUTEUR_DEFAUT = 820

BANDEAU = 96               # hauteur du bandeau d'en-tête
COLONNE_GAUCHE = 380       # position du filet vertical de séparation
# 132 px, pas 104. La maquette HTML tient à 104 parce qu'Archivo Narrow est
# plus étroite qu'Arial Narrow ; en Tkinter, « BERTRAND MALICORNE » mesure
# 120 px à 9 pt et 24 des 48 noms de l'archive étaient tronqués. À 132 px,
# aucun ne l'est plus, et la transcription perd 28 px sur 572.
GOUTTIERE = 132            # colonne d'auteur dans la transcription
MARGE = 26

# 160 px : « Docteur Léon Fabre », le nom le plus long de l'archive, mesure
# 122 px en Arial Narrow 12 gras. À 140 px de carton, « Hélène Mauvoisin »
# était déjà tronqué. La colonne suit : 2 × 160 + 8 + 2 × 26 = 380.
FICHE_L = 160              # largeur d'une fiche suspect
FICHE_H = 220              # hauteur nominale
FICHE_H_MIN = 112          # hauteur plancher : la fenêtre minimale y tient
# Nom (20 px) + rôle sur deux lignes (32 px) + 8 px de respiration. Deux
# lignes, parce que « Bibliothécaire en chef du fonds ancien » mesure 176 px
# pour 146 px utiles : sur une ligne, un rôle sur trois était tronqué.
BLOC_TEXTE_FICHE = 60
# En dessous de cette hauteur de carton, le bloc à deux lignes ne laisse plus
# de place à la plus petite variante de portrait (72 px) : on repasse à une
# ligne, tronquée. N'arrive qu'à la taille minimale de fenêtre.
FICHE_H_DEUX_LIGNES = 180
ECART_FICHE = 8

PORTRAIT_L = FICHE_L - 2   # le portrait occupe toute la largeur du carton

# Variantes de portrait préparées au build : (suffixe, hauteur). Tkinter ne
# sait pas redimensionner une image, donc la vue choisit la plus grande qui
# tient dans la place disponible.
#
# 160 est la hauteur exacte d'une fiche nominale (FICHE_H 220 - BLOC 60).
# Sans elle, la vue retombait sur 140 et laissait une bande grise de 20 px
# sous chaque portrait.
PORTRAITS = (("", 172), ("_plein", 160), ("_moyen", 140), ("_compact", 112),
             ("_mini", 72))

# Bandeau des fiches courtes : 158 × 72, cadré sur les yeux. À la taille
# minimale de fenêtre, une fiche ne fait que 112 px de haut ; le portrait
# n'y a plus que 72 px, et un recadrage par le haut n'y laissait que du front.
# (Ne pas confondre avec BANDEAU, la hauteur du bandeau d'en-tête.)
SUFFIXE_BANDEAU = "_bandeau"

# Les quatre portraits livrés. Une affaire générée invente ses propres noms :
# on retombe alors sur le portrait de même rang, pour que chaque fiche reste
# illustrée. L'ordre suit celui de la planche de référence.
PORTRAITS_RANG = ("Hélène Vasseur", "Bastien Roux",
                  "Nadia Belkacem", "Gaspard Lenoir")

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


def caler_echelle(racine) -> None:
    """Fixe `tk scaling` à 96 DPI, pour que les points tombent sur la grille.

    Tk convertit une taille en points par `scaling / 72`. Sur un écran à
    125 %, `scaling` vaut 1,6683 : « Arial Narrow 9 » mesure 119 px au lieu de
    105, et « HÉLÈNE MAUVOISIN » déborde de sa gouttière de 104 px. Toute la
    mise en page est en pixels (FICHE_L, GOUTTIERE, BANDEAU) : elle a été
    dessinée et mesurée à 96 DPI. Sans ce calage, chaque police est 25 % trop
    large et les libellés se tronquent sur un écran haute densité.

    Le prix est assumé : le texte garde sa taille en pixels, donc il paraît
    un peu plus petit sur un écran à 125 %. L'autre choix — agrandir toutes
    les constantes de mise en page — demanderait de multiplier chaque
    coordonnée du dessin, pour un gain de lisibilité que le système
    d'exploitation apporte déjà par sa propre mise à l'échelle.
    """
    try:
        racine.tk.call("tk", "scaling", 1.3333)
    except Exception:
        pass


def polices(racine) -> Polices:
    """Construit les polices une fois la racine Tk créée."""
    caler_echelle(racine)
    _charger_polices_personnalisees()
    disponibles = set(tkfont.families(racine))

    def choisir(candidats, taille, graisse="normal"):
        famille = next((f for f in candidats if f in disponibles), candidats[-1])
        return (famille, taille, graisse)

    return Polices(
        titre=choisir(FAMILLES_TITRE, 21, "bold"),
        etiquette=choisir(FAMILLES_TITRE, 9),
        nom=choisir(FAMILLES_TITRE, 12, "bold"),
        role=choisir(FAMILLES_TITRE, 10),
        corps=choisir(FAMILLES_MONO, 12),
        chiffre=choisir(FAMILLES_MONO, 16, "bold"),
        bouton=choisir(FAMILLES_TITRE, 10, "bold"),
        petit=choisir(FAMILLES_MONO, 9),
    )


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
    """Taille de fenêtre qui tient sur l'écran.

    Le processus est déclaré DPI-aware (`rendre_dpi_aware`) : `geometry` et
    `winfo_screenwidth/height` parlent alors tous deux en pixels *physiques*,
    et il n'y a plus de facteur à appliquer. La version précédente divisait
    par `tk scaling / 1.3333`, ce qui rapetissait la fenêtre de 20 % sur un
    écran à 125 % — et, combiné aux polices en points, faisait déborder
    chaque libellé de sa colonne.
    """
    largeur_ecran = racine.winfo_screenwidth()
    hauteur_ecran = racine.winfo_screenheight()
    largeur = min(LARGEUR_DEFAUT, largeur_ecran - 60)
    hauteur = min(HAUTEUR_DEFAUT, hauteur_ecran - 110)
    return f"{int(max(LARGEUR_MIN, largeur))}x{int(max(HAUTEUR_MIN, hauteur))}"


# ---------- assets ----------
def portrait(nom: str, hauteur: int = PORTRAITS[0][1],
             rang: int | None = None) -> Path | None:
    """Portrait dont la hauteur tient dans `hauteur`. None si aucun.

    Quatre variantes sont préparées au build. Tkinter ne sait pas redimensionner
    une image : la vue demande la plus grande qui tient dans la fiche.

    Une affaire générée invente ses noms, donc `nom` ne correspond à aucun
    fichier. `rang` (0–3) désigne alors le portrait de même position dans
    l'affaire : chaque fiche reste illustrée, avec un visage stable d'une
    partie à l'autre.
    """
    candidats = [nom]
    if rang is not None and 0 <= rang < len(PORTRAITS_RANG):
        candidats.append(PORTRAITS_RANG[rang])
    for suffixe, taille in PORTRAITS:
        if taille > hauteur:
            continue
        for candidat in candidats:
            chemin = DOSSIER_PORTRAITS / f"{candidat}{suffixe}.png"
            if chemin.is_file():
                return chemin
    return None


def bandeau(nom: str, rang: int | None = None) -> Path | None:
    """Bandeau 158 × 72 cadré sur les yeux, pour les fiches courtes."""
    candidats = [nom]
    if rang is not None and 0 <= rang < len(PORTRAITS_RANG):
        candidats.append(PORTRAITS_RANG[rang])
    for candidat in candidats:
        chemin = DOSSIER_PORTRAITS / f"{candidat}{SUFFIXE_BANDEAU}.png"
        if chemin.is_file():
            return chemin
    return None


def icone(nom: str) -> Path | None:
    chemin = DOSSIER_ICONES / f"{nom}.png"
    return chemin if chemin.is_file() else None


# Les six ambiances livrées, dans l'ordre de la planche. Une affaire générée
# n'a pas encore de lieu quand on les affiche : on en choisit une de façon
# stable à partir de la graine, pour que la même partie montre toujours la
# même image.
AMBIANCES = ("bureau_enquete", "conservatoire_piano", "couloir",
             "demeure_nuit", "escalier", "rue_pluvieuse")


def ambiance(graine: int = 0) -> Path | None:
    """Illustration de lieu, choisie de façon stable pour une graine."""
    if not AMBIANCES:
        return None
    nom = AMBIANCES[graine % len(AMBIANCES)]
    chemin = DOSSIER_AMBIANCES / f"{nom}.png"
    return chemin if chemin.is_file() else None


def texture(nom: str) -> Path | None:
    chemin = DOSSIER_TEXTURES / f"{nom}.png"
    return chemin if chemin.is_file() else None


def logo(nom: str) -> Path | None:
    chemin = DOSSIER_LOGO / f"{nom}.png"
    return chemin if chemin.is_file() else None


def element_ui(nom: str) -> Path | None:
    chemin = DOSSIER_UI / f"{nom}.png"
    return chemin if chemin.is_file() else None
