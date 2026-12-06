"""Primitives de dessin sur Canvas. Aucune règle de jeu, aucun état.

Tkinter ne sait pas faire de filets fins, de coins nets ni de transparence.
Tout est donc dessiné : rectangles, lignes, texte, images. Ce module ne
connaît que des coordonnées et des jetons de theme.py.
"""
from __future__ import annotations

import tkinter as tk
from pathlib import Path

from . import theme


class Toile:
    """Un Canvas avec des raccourcis de dessin et un cache d'images.

    Tkinter détruit une image si plus aucune référence Python ne la tient :
    le cache est donc obligatoire, pas une optimisation.
    """

    def __init__(self, parent, **kw):
        self.canvas = tk.Canvas(parent, highlightthickness=0, bd=0,
                                bg=theme.PAPIER, **kw)
        self._images: dict[str, tk.PhotoImage] = {}

    # ---------- cycle de vie ----------
    def pack(self, **kw):
        self.canvas.pack(**kw)
        return self

    def place(self, **kw):
        self.canvas.place(**kw)
        return self

    def effacer(self, tag: str | None = None) -> None:
        self.canvas.delete(tag) if tag else self.canvas.delete("all")

    def lier(self, evenement: str, fonction) -> None:
        self.canvas.bind(evenement, fonction)

    def configurer(self, **kw) -> None:
        self.canvas.configure(**kw)

    # ---------- images ----------
    def image(self, chemin: Path | str | None, cle: str | None = None,
              sous_echantillon: int = 1) -> tk.PhotoImage | None:
        """Charge et met en cache une image. None si le fichier manque."""
        if chemin is None:
            return None
        chemin = Path(chemin)
        if not chemin.is_file():
            return None
        identifiant = f"{chemin}|{sous_echantillon}"
        if identifiant in self._images:
            return self._images[identifiant]
        try:
            image = tk.PhotoImage(file=str(chemin))
            if sous_echantillon > 1:
                image = image.subsample(sous_echantillon, sous_echantillon)
        except tk.TclError:
            return None
        self._images[identifiant] = image
        return image

    def poser_image(self, x: int, y: int, chemin, cle: str | None = None,
                    sous_echantillon: int = 1, tags=()) -> int | None:
        image = self.image(chemin, cle, sous_echantillon)
        if image is None:
            return None
        return self.canvas.create_image(x, y, image=image, anchor="nw", tags=tags)

    # ---------- formes ----------
    def rect(self, x1, y1, x2, y2, remplissage=None, contour=None,
             epaisseur=1, tags=()) -> int:
        return self.canvas.create_rectangle(
            x1, y1, x2, y2, fill=remplissage or "",
            outline=contour or "", width=epaisseur, tags=tags)

    def filet(self, x1, y1, x2, y2, couleur=None, epaisseur=1, tags=()) -> int:
        return self.canvas.create_line(
            x1, y1, x2, y2, fill=couleur or theme.FILET, width=epaisseur, tags=tags)

    def texte(self, x, y, contenu: str, police, couleur=None, ancre="nw",
              largeur=None, tags=()) -> int:
        options = dict(text=contenu, font=police, fill=couleur or theme.ENCRE,
                       anchor=ancre, tags=tags)
        if largeur:
            options["width"] = largeur
        return self.canvas.create_text(x, y, **options)

    def ovale(self, x1, y1, x2, y2, remplissage=None, contour=None,
              epaisseur=1, tags=()) -> int:
        return self.canvas.create_oval(
            x1, y1, x2, y2, fill=remplissage or "",
            outline=contour or "", width=epaisseur, tags=tags)

    # ---------- interrogation ----------
    def bbox(self, tag: str):
        return self.canvas.bbox(tag)

    def deplacer(self, tag: str, dx: int, dy: int) -> None:
        self.canvas.move(tag, dx, dy)

    def configurer_element(self, element: int, **kw) -> None:
        self.canvas.itemconfigure(element, **kw)

    def hauteur_texte(self, contenu: str, police, largeur: int) -> int:
        """Hauteur qu'occupera un texte enroulé à la largeur donnée."""
        element = self.canvas.create_text(
            0, 0, text=contenu, font=police, width=largeur, anchor="nw")
        boite = self.canvas.bbox(element)
        self.canvas.delete(element)
        return (boite[3] - boite[1]) if boite else 0

    def largeur_texte(self, contenu: str, police) -> int:
        """Largeur d'une ligne de texte, sans enroulement."""
        if not contenu:
            return 0
        element = self.canvas.create_text(
            0, 0, text=contenu, font=police, anchor="nw")
        boite = self.canvas.bbox(element)
        self.canvas.delete(element)
        return (boite[2] - boite[0]) if boite else 0

    def tronquer(self, contenu: str, police, largeur: int) -> str:
        """Coupe un texte à la largeur donnée, avec une ellipse.

        Tkinter n'a pas d'ellipsis : on retire des caractères jusqu'à ce que
        la ligne tienne. Le résultat est mis en cache par la mesure elle-même,
        qui reste bon marché pour les quelques textes d'un écran.
        """
        if self.largeur_texte(contenu, police) <= largeur:
            return contenu
        coupe = contenu
        while coupe and self.largeur_texte(coupe + "…", police) > largeur:
            coupe = coupe[:-1]
        return (coupe.rstrip() + "…") if coupe else ""


def melanger(couleur_a: str, couleur_b: str, part: float) -> str:
    """Interpole deux couleurs hexadécimales. part=0 → a, part=1 → b."""
    a = tuple(int(couleur_a[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(couleur_b[i:i + 2], 16) for i in (1, 3, 5))
    melange = tuple(round(x + (y - x) * part) for x, y in zip(a, b))
    return "#{:02X}{:02X}{:02X}".format(*melange)
