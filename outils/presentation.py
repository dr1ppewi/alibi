"""Génère PRESENTATION.pdf — dossier de présentation du projet ALIBI.

Usage : python outils/presentation.py
Sortie : PRESENTATION.pdf à la racine du projet.
"""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image,
                                NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Preformatted, Spacer, Table, TableStyle)

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "PRESENTATION.pdf"

# ---------- palette, échantillonnée sur les assets ----------
PAPIER = colors.HexColor("#E2CFBA")
PAPIER_CLAIR = colors.HexColor("#EFE2D0")
COPIE = colors.HexColor("#C5C2BB")
ENCRE = colors.HexColor("#23211E")
CARBONE = colors.HexColor("#2B4A63")
TAMPON = colors.HexColor("#AB4837")
MACHINE = colors.HexColor("#6E6459")
FILET = colors.HexColor("#C0AE97")
FILET_FORT = colors.HexColor("#8A7A66")
KRAFT = colors.HexColor("#BE9467")

LARGEUR, HAUTEUR = A4
MARGE = 20 * mm
LARGEUR_UTILE = LARGEUR - 2 * MARGE


def _enregistrer(nom: str, chemins: list[Path]) -> bool:
    for chemin in chemins:
        if chemin.is_file():
            try:
                pdfmetrics.registerFont(TTFont(nom, str(chemin)))
                return True
            except Exception:
                continue
    return False


def _polices() -> tuple[str, str, str, str]:
    """Archivo Narrow / Courier Prime si présentes, sinon Arial Narrow / Consolas.

    Les polices du projet sont dans assets/polices ; à défaut on prend celles
    de Windows, qui ont les accents et les guillemets français.
    """
    dossier = RACINE / "assets" / "polices"
    win = Path("C:/Windows/Fonts")
    titre = _enregistrer("Titre", [dossier / "ArchivoNarrow-Regular.ttf",
                                   win / "ARIALN.TTF"])
    gras = _enregistrer("TitreGras", [dossier / "ArchivoNarrow-Bold.ttf",
                                      win / "ARIALNB.TTF"])
    mono = _enregistrer("Mono", [dossier / "CourierPrime-Regular.ttf",
                                 win / "consola.ttf"])
    mono_gras = _enregistrer("MonoGras", [dossier / "CourierPrime-Bold.ttf",
                                          win / "consolab.ttf"])
    return (("Titre" if titre else "Helvetica"),
            ("TitreGras" if gras else "Helvetica-Bold"),
            ("Mono" if mono else "Courier"),
            ("MonoGras" if mono_gras else "Courier-Bold"))


TITRE, TITRE_GRAS, MONO, MONO_GRAS = _polices()


def styles() -> dict[str, ParagraphStyle]:
    return {
        "sur_titre": ParagraphStyle("sur_titre", fontName=TITRE, fontSize=8.5,
                                    leading=11, textColor=MACHINE,
                                    spaceAfter=2 * mm),
        "h1": ParagraphStyle("h1", fontName=TITRE_GRAS, fontSize=23, leading=26,
                             textColor=ENCRE, spaceAfter=2.6 * mm),
        "h2": ParagraphStyle("h2", fontName=TITRE_GRAS, fontSize=12.5, leading=15,
                             textColor=ENCRE, spaceBefore=4 * mm,
                             spaceAfter=1.6 * mm),
        "h3": ParagraphStyle("h3", fontName=TITRE_GRAS, fontSize=10.5, leading=13,
                             textColor=CARBONE, spaceBefore=3 * mm,
                             spaceAfter=1 * mm),
        "corps": ParagraphStyle("corps", fontName=TITRE, fontSize=9.6, leading=13.4,
                                textColor=ENCRE, alignment=TA_LEFT,
                                spaceAfter=2.1 * mm),
        "petit": ParagraphStyle("petit", fontName=TITRE, fontSize=8.5, leading=11.5,
                                textColor=MACHINE, spaceAfter=1.5 * mm),
        "code": ParagraphStyle("code", fontName=MONO, fontSize=7.6, leading=10.2,
                               textColor=ENCRE, leftIndent=3 * mm,
                               rightIndent=3 * mm, spaceBefore=1 * mm,
                               spaceAfter=1 * mm),
        "cellule": ParagraphStyle("cellule", fontName=TITRE, fontSize=8.8,
                                  leading=11.5, textColor=ENCRE),
        "cellule_gras": ParagraphStyle("cellule_gras", fontName=TITRE_GRAS,
                                       fontSize=8.8, leading=11.5, textColor=ENCRE),
        "cellule_mono": ParagraphStyle("cellule_mono", fontName=MONO, fontSize=8,
                                       leading=11, textColor=CARBONE),
        "citation": ParagraphStyle("citation", fontName=MONO, fontSize=9,
                                   leading=13, textColor=CARBONE,
                                   leftIndent=4 * mm, rightIndent=4 * mm,
                                   spaceBefore=1 * mm, spaceAfter=1 * mm),
    }


S = styles()


# ---------- briques ----------
def P(texte: str, style: str = "corps") -> Paragraph:
    return Paragraph(texte, S[style])


def puces(lignes: list[str], style: str = "corps") -> list:
    return [Paragraph(f"<bullet>&bull;</bullet>{l}", S[style]) for l in lignes]


def code(texte: str) -> Table:
    """Bloc de code sur fond copie, filet fin. Preformatted garde l'indentation."""
    para = Preformatted(texte, S["code"])
    t = Table([[para]], colWidths=[LARGEUR_UTILE])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#D8D4CB")),
        ("BOX", (0, 0), (-1, -1), 0.4, FILET),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def encadre(titre: str, texte: str, couleur=CARBONE) -> Table:
    """Encadré à filet gauche coloré."""
    contenu = [Paragraph(f"<b>{titre}</b>", S["cellule_gras"]),
               Paragraph(texte, S["cellule"])]
    t = Table([[contenu]], colWidths=[LARGEUR_UTILE])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PAPIER_CLAIR),
        ("LINEBEFORE", (0, 0), (0, -1), 2.2, couleur),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def tableau(entetes: list[str], lignes: list[list], largeurs: list[float],
            mono_col: int | None = None, entetes_visibles: bool = True) -> Table:
    donnees = []
    if entetes_visibles:
        donnees.append([Paragraph(h, S["cellule_gras"]) for h in entetes])
    for ligne in lignes:
        cellules = []
        for i, c in enumerate(ligne):
            style = "cellule_mono" if (mono_col is not None and i == mono_col) else "cellule"
            cellules.append(Paragraph(str(c), S[style]))
        donnees.append(cellules)
    t = Table(donnees, colWidths=largeurs, repeatRows=1 if entetes_visibles else 0)
    regles = [("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("LEFTPADDING", (0, 0), (-1, -1), 3),
              ("RIGHTPADDING", (0, 0), (-1, -1), 6),
              ("TOPPADDING", (0, 0), (-1, -1), 3.5),
              ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]
    if entetes_visibles:
        regles += [("LINEBELOW", (0, 0), (-1, 0), 0.9, FILET_FORT),
                   ("LINEBELOW", (0, 1), (-1, -1), 0.3, FILET)]
    else:
        regles += [("LINEBELOW", (0, 0), (-1, -1), 0.3, FILET)]
    t.setStyle(TableStyle(regles))
    return t


def image(chemin: Path, largeur: float) -> Image:
    from PIL import Image as PILImage  # reportlab sait lire sans PIL, mais on mesure
    with PILImage.open(chemin) as im:
        l, h = im.size
    return Image(str(chemin), width=largeur, height=largeur * h / l)


# ---------- gabarit de page ----------
class Document(BaseDocTemplate):
    def __init__(self, chemin, **kw):
        super().__init__(chemin, pagesize=A4, leftMargin=MARGE,
                         rightMargin=MARGE, topMargin=MARGE,
                         bottomMargin=MARGE, **kw)
        self._section = ""

    def section(self, texte: str) -> None:
        self._section = texte

    def _habillage(self, toile, doc) -> None:
        """En-tête et pied, dessinés en fin de page : la section est connue."""
        toile.saveState()
        toile.setStrokeColor(FILET_FORT)
        toile.setLineWidth(0.8)
        toile.line(MARGE, HAUTEUR - MARGE + 6 * mm,
                   LARGEUR - MARGE, HAUTEUR - MARGE + 6 * mm)
        toile.setFont(TITRE, 7.5)
        toile.setFillColor(MACHINE)
        toile.drawString(MARGE, HAUTEUR - MARGE + 8 * mm, "ALIBI — DOSSIER DE PROJET")
        toile.drawRightString(LARGEUR - MARGE, HAUTEUR - MARGE + 8 * mm,
                              self._section.upper())
        toile.line(MARGE, MARGE - 6 * mm, LARGEUR - MARGE, MARGE - 6 * mm)
        toile.drawString(MARGE, MARGE - 10 * mm,
                         "Python 3.10+ · Tkinter · bibliothèque standard")
        toile.drawRightString(LARGEUR - MARGE, MARGE - 10 * mm, str(doc.page))
        toile.restoreState()


class Section(Flowable):
    """Pose la section courante ; l'en-tête est dessiné en fin de page."""

    def __init__(self, doc: "Document", texte: str):
        super().__init__()
        self.doc = doc
        self.texte = texte

    def wrap(self, *_):
        return 0, 0

    def draw(self):
        self.doc._section = self.texte


# ---------- pages ----------
def page_couverture(doc: Document) -> list:
    logo = RACINE / "assets" / "logo" / "alibi_wordmark.png"
    elements = [Spacer(1, 42 * mm)]
    if logo.is_file():
        elements.append(image(logo, 62 * mm))
    elements += [
        Spacer(1, 10 * mm),
        P("DOSSIER DE PROJET", "sur_titre"),
        P("Un jeu de déduction<br/>dont l'adversaire est généré", "h1"),
        Spacer(1, 4 * mm),
        P("Une IA invente une affaire criminelle, incarne les quatre suspects, "
          "et se trahit en confrontation. Le joueur est l'inspecteur : il "
          "interroge, confronte, accuse.", "corps"),
        Spacer(1, 12 * mm),
    ]
    chiffres = [
        ["2 200", "lignes de Python", "dont 590 de tests"],
        ["0", "dépendance externe", "bibliothèque standard"],
        ["26 s", "génération médiane", "d'une affaire complète"],
        ["12", "affaires hors ligne", "48 suspects jouables"],
    ]
    t = Table([[Paragraph(f"<font size=17><b>{c[0]}</b></font><br/>"
                          f"<font size=8 color='#6E6459'>{c[1].upper()}</font><br/>"
                          f"<font size=7.5 color='#8A7A66'>{c[2]}</font>", S["cellule"])
                for c in chiffres]],
              colWidths=[LARGEUR_UTILE / 4] * 4)
    t.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.2, ENCRE),
        ("LINEBEFORE", (1, 0), (-1, -1), 0.3, FILET),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements += [t, Spacer(1, 14 * mm)]

    # bande de portraits : les quatre suspects de la première affaire
    portraits = [RACINE / "assets" / "portraits" / f"{n}.png"
                 for n in ("Hélène Vasseur", "Bastien Roux",
                           "Nadia Belkacem", "Gaspard Lenoir")]
    if all(p.is_file() for p in portraits):
        largeur = (LARGEUR_UTILE - 3 * 3 * mm) / 4
        cellules = [image(p, largeur) for p in portraits]
        bande = Table([cellules], colWidths=[largeur + 3 * mm] * 4)
        bande.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3 * mm),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        elements += [bande, Spacer(1, 3 * mm),
                     P("Les quatre suspects de « Le piano du troisième étage » — "
                       "portraits générés, livrés dans assets/portraits/.",
                       "petit")]

    elements += [Spacer(1, 12 * mm),
                 P("Version 1.0.0 · décembre 2026 · licence MIT", "petit")]
    return elements


def page_sommaire(doc: Document) -> list:
    elements = [P("SOMMAIRE", "sur_titre"), P("Ce que contient ce dossier", "h1")]
    sections = [
        ("01", "Le concept", "Le pitch, la boucle de jeu, le barème"),
        ("02", "L'idée centrale", "L'information asymétrique et les trois prompts"),
        ("03", "L'architecture", "Trois couches qui s'ignorent, quatorze modules"),
        ("04", "Le moteur", "L'objet Partie, ses invariants, ses compteurs"),
        ("05", "Le modèle du domaine", "Affaire, Suspect, Verdict — validés à la construction"),
        ("06", "Le réseau", "Client HTTP, réessais, disjoncteur, sortie structurée"),
        ("07", "Le JSON fiable", "Trois filets pour transformer du texte en données"),
        ("08", "Le mode hors ligne", "Archives, mots-clés, écriture atomique"),
        ("09", "L'interface", "Le procès-verbal : thème, canvas, thread ouvrier"),
        ("10", "La qualité", "70 tests, robustesse, distribution"),
        ("11", "Limites et pistes", "Ce qui manque, ce qui vient ensuite"),
        ("12", "Annexes", "Commandes, configuration, arborescence"),
    ]
    lignes = [[Paragraph(f"<font name='{MONO_GRAS}' color='#AB4837'>{n}</font>",
                         S["cellule"]),
               Paragraph(f"<b>{t}</b>", S["cellule"]),
               Paragraph(d, S["cellule"])] for n, t, d in sections]
    t = Table(lignes, colWidths=[12 * mm, 52 * mm, LARGEUR_UTILE - 64 * mm])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, FILET),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements += [t, Spacer(1, 8 * mm),
                 encadre("Comment lire ce dossier",
                         "Chaque section tient sur une ou deux pages et se lit "
                         "seule. Les encadrés bleus donnent le pourquoi d'une "
                         "décision ; les blocs sur fond gris sont des extraits "
                         "du code réel, pas des illustrations."),
                 P("Les trois idées à retenir", "h2")]
    idees = [
        ("L'adversaire est généré",
         "Aucun scénario écrit à la main : l'affaire, les personnalités et les "
         "répliques sont produites à chaque partie."),
        ("La mécanique est dans le prompt",
         "Le coupable se trahit parce qu'une consigne en français le lui "
         "demande — pas parce qu'une ligne de code le prévoit."),
        ("Trois couches qui s'ignorent",
         "Le moteur ne connaît ni Tkinter ni HTTP. C'est ce qui rend le jeu "
         "testable sans réseau et jouable sans clé."),
    ]
    lignes = [[Paragraph(f"<font name='{MONO_GRAS}' color='#AB4837'>{i + 1}</font>",
                         S["cellule"]),
               Paragraph(f"<b>{t}</b>", S["cellule"]),
               Paragraph(d, S["cellule"])] for i, (t, d) in enumerate(idees)]
    t = Table(lignes, colWidths=[10 * mm, 46 * mm, LARGEUR_UTILE - 56 * mm])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, FILET),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements += [t, Spacer(1, 9 * mm), P("La fiche technique", "h2")]
    lignes = [
        ["<b>Version</b>", "1.0.0 — décembre 2026"],
        ["<b>Licence</b>", "MIT"],
        ["<b>Langage</b>", "Python 3.10+ (développé sur 3.12)"],
        ["<b>Interface</b>", "Tkinter, un seul Canvas"],
        ["<b>Dépendances</b>", "aucune — bibliothèque standard uniquement"],
        ["<b>Taille</b>", "≈ 2 200 lignes de Python, dont 590 de tests"],
        ["<b>Tests</b>", "70, en 56 ms, sans réseau ni fenêtre"],
        ["<b>Hors ligne</b>", "12 affaires, 48 suspects, embarquées dans le paquet"],
        ["<b>Fournisseur</b>", "toute API compatible OpenAI (/chat/completions)"],
    ]
    elements += [tableau([], lignes,
                         [34 * mm, LARGEUR_UTILE - 34 * mm], entetes_visibles=False)]
    return elements


def page_concept(doc: Document) -> list:
    elements = [P("01 · LE CONCEPT", "sur_titre"),
        P("Un adversaire qui n'est pas scripté", "h1"),
        P("Dans un jeu d'enquête classique, tout est écrit : le coupable est dans "
          "un fichier, les répliques sont dans un fichier, et la deuxième partie "
          "ressemble à la première. Ici, il n'y a <b>aucun contenu écrit à la "
          "main</b>. L'affaire, les personnalités, les alibis, les secrets, les "
          "réponses et les scènes de confrontation sont produits par un modèle "
          "de langage au moment où l'on joue.", "corps"),
        P("Les douze affaires présentes dans le dépôt sont un filet de "
          "sécurité pour jouer hors ligne. Tout le reste est généré.", "corps"),
        P("La boucle de jeu, en quatre gestes", "h2"),
    ]
    gestes = [
        ("1", "Lire", "L'IA écrit le résumé du crime : qui est mort, où, quand, "
                      "et ce que tout le monde sait."),
        ("2", "Interroger", "On clique sur une fiche, on tape une question en "
                            "français normal. Le suspect répond à la première "
                            "personne, en une à trois phrases."),
        ("3", "Confronter", "On sélectionne deux fiches. L'IA écrit une scène de "
                            "quatre à six répliques où les deux se coupent la "
                            "parole. Si le coupable est dans le duo, il laisse "
                            "échapper un détail qu'il ne pouvait pas connaître."),
        ("4", "Accuser", "On désigne un nom. Verdict immédiat, score, et la "
                         "partie entre au palmarès."),
    ]
    lignes = [[Paragraph(f"<font name='{MONO_GRAS}' size=13 color='#AB4837'>{n}</font>",
                         S["cellule"]),
               Paragraph(f"<b>{t}</b>", S["cellule"]),
               Paragraph(d, S["cellule"])] for n, t, d in gestes]
    t = Table(lignes, colWidths=[10 * mm, 26 * mm, LARGEUR_UTILE - 36 * mm])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, FILET),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements += [t, Spacer(1, 4 * mm),
                 P("Le barème", "h2"),
                 P("Il est volontairement simple, et c'est lui qui crée la "
                   "tension : chaque question coûte 40 points, chaque "
                   "confrontation 100. On peut donc gagner en posant beaucoup "
                   "de questions, mais le score s'effondre. Il faut être "
                   "<b>efficace</b>, pas bavard.", "corps"),
                 code("score = max(0, 1000 − 40 × questions − 100 × confrontations\n"
                      "            + 300 si bonne accusation)"),
                 Spacer(1, 2 * mm),
                 encadre("Une panne ne se paie jamais",
                         "Si l'appel réseau échoue, le compteur est décrémenté "
                         "avant que l'exception ne remonte. Le joueur ne perd "
                         "jamais de points pour une coupure qui ne vient pas de "
                         "lui."),
                 P("Éviter que l'IA se répète", "h2"),
                 P("Deux générations consécutives ont donné le même titre. Un "
                   "modèle de langage a des <b>attracteurs</b> : sans contrainte, "
                   "il retombe sur les mêmes décors — le conservatoire, le "
                   "manoir, la librairie. On ne le laisse donc pas choisir : "
                   "quatre axes sont tirés <b>par graine</b> et injectés comme "
                   "contraintes.", "corps"),
                 code("def _axe(nom: str, graine: int) -> str:\n"
                      "    valeurs = AXES[nom]\n"
                      "    return valeurs[graine % len(valeurs)]"),
                 Spacer(1, 2 * mm),
                 encadre("Ce qu'on peut décider en code, on ne le demande pas au modèle",
                         "Le décor, l'époque et le mobile sont tirés en Python. "
                         "Le modèle ne fait que les habiller. Vérifié sur douze "
                         "affaires : aucun doublon de décor ni de titre."),
                 Spacer(1, 2 * mm),
                 P("Quatre axes, 1 920 combinaisons : <b>lieu</b> (12 valeurs), "
                   "<b>époque</b> (5), <b>mobile</b> (8) et <b>forme du "
                   "titre</b> (4).", "corps"),
                 P("Le barème en trois parties", "h2")]
    lignes = [
        ["<b>Partie bâclée</b>", "20 questions, 3 confrontations, mauvaise accusation",
         "max(0, 1000 − 800 − 300) = <b>0</b>"],
        ["<b>Partie correcte</b>", "8 questions, 1 confrontation, bonne accusation",
         "1000 − 320 − 100 + 300 = <b>880</b>"],
        ["<b>Partie parfaite</b>", "3 questions, 0 confrontation, bonne accusation",
         "1000 − 120 + 300 = <b>1 180</b>"],
    ]
    elements += [tableau(["Cas", "Déroulé", "Score"], lignes,
                         [34 * mm, 84 * mm, LARGEUR_UTILE - 118 * mm])]
    return elements


def page_asymetrie(doc: Document) -> list:
    elements = [P("02 · L'IDÉE CENTRALE", "sur_titre"),
        P("L'information asymétrique", "h1"),
        P("C'est le cœur du projet. Le modèle reçoit, pour chaque suspect, "
          "<b>tout</b> : son rôle, sa personnalité, son alibi, son secret "
          "innocent, et ce qu'il a réellement vu cette nuit-là. Il sait aussi "
          "qui est le coupable. Le joueur, lui, ne reçoit que le résumé du "
          "crime, les noms, les rôles et les alibis déclarés.", "corps"),
    ]
    gauche = [Paragraph("<b>CE QUE L'IA SAIT</b>", S["cellule_gras"]),
              Paragraph("qui est le coupable<br/>le secret de chacun<br/>"
                        "ce que chacun a vu<br/>la personnalité de chacun",
                        S["cellule"])]
    droite = [Paragraph("<b>CE QUE LE JOUEUR SAIT</b>", S["cellule_gras"]),
              Paragraph("le résumé du crime<br/>les noms et les rôles<br/>"
                        "les alibis déclarés<br/>rien d'autre", S["cellule"])]
    t = Table([[gauche, droite]], colWidths=[LARGEUR_UTILE / 2] * 2)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#D8D4CB")),
        ("BACKGROUND", (1, 0), (1, 0), PAPIER_CLAIR),
        ("BOX", (0, 0), (0, 0), 0.5, FILET_FORT),
        ("BOX", (1, 0), (1, 0), 0.5, FILET_FORT),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements += [t, Spacer(1, 4 * mm),
                 P("Les consignes interdisent au modèle de livrer ces "
                   "informations d'un coup :", "corps"),
                 code("« ne livre ni ton secret ni ce que tu as vu du premier coup »"),
                 P("Donc le joueur doit <b>insister</b> pour obtenir un indice. "
                   "Et comme le coupable reçoit une consigne différente des "
                   "innocents, il ment — mais il ment avec un détail de trop.",
                   "corps"),
                 encadre("La mécanique est dans le prompt, pas dans le code",
                         "Pas une ligne de Python ne dit « le coupable doit se "
                         "trahir ». C'est écrit en français dans le prompt de "
                         "confrontation. Le code ne fait que transmettre "
                         "l'information cachée au modèle."),
                 P("Les trois prompts", "h2")]
    lignes = [
        ["<b>SYSTEME_AFFAIRE</b>", "auteur de romans policiers",
         "l'affaire complète, en JSON"],
        ["<b>SYSTEME_SUSPECT</b>", "acteur qui incarne un personnage",
         "une réponse de 1 à 3 phrases"],
        ["<b>SYSTEME_CONFRONTATION</b>", "scénariste",
         "une scène de 4 à 6 répliques"],
    ]
    elements += [tableau(["Prompt", "Rôle", "Ce qu'il produit"], lignes,
                         [46 * mm, 58 * mm, LARGEUR_UTILE - 104 * mm]),
                 P("Un échange type", "h2"),
                 P("Affaire « Le piano du troisième étage », suspecte Hélène "
                   "Vasseur, professeure de piano — et coupable. Reconstitution "
                   "du comportement attendu, pas une transcription.", "corps"),
                 code("VOUS     Où étiez-vous à minuit ?\n"
                      "HÉLÈNE   Dans la salle 12, à répéter. Je ne bouge pas de là\n"
                      "         avant une heure du matin, tout le monde le sait.\n"
                      "\n"
                      "VOUS     La clé de la salle 12 était sur le rebord de la fenêtre.\n"
                      "HÉLÈNE   … Je ne vois pas ce que ça change. Elle a dû glisser.\n"
                      "         Ce n'est pas moi qui l'ai posée là."),
                 Spacer(1, 2 * mm),
                 P("Le premier échange est un alibi récité. Le second contient un "
                   "détail qu'elle ne pouvait pas connaître — la position de la "
                   "clé — et une dénégation immédiate, sans qu'on l'ait "
                   "accusée. C'est exactement ce que le joueur doit repérer.",
                   "corps"),
                 Spacer(1, 4 * mm),
                 P("Ce que reçoit chaque appel", "h2")]
    lignes = [
        ["<b>Affaire</b>", "le rôle d'auteur, le format JSON imposé",
         "graine, décor, époque, mobile, forme du titre"],
        ["<b>Suspect</b>", "l'affaire, la personnalité, l'alibi, le secret, "
                           "ce qu'il a vu, son camp",
         "la question du joueur + les six derniers échanges"],
        ["<b>Confrontation</b>", "l'affaire, les deux noms, l'identité du coupable",
         "la demande de scène, 4 à 6 répliques"],
    ]
    elements += [tableau(["Appel", "Prompt système", "Message utilisateur"], lignes,
                         [26 * mm, 74 * mm, LARGEUR_UTILE - 100 * mm])]
    return elements


def page_prompts(doc: Document) -> list:
    elements = [P("02 · L'IDÉE CENTRALE", "sur_titre"),
        P("Les deux camps", "h1"),
        P("Le prompt de suspect est un prompt de jeu de rôle. Il contient "
          "l'affaire telle que tout le monde la connaît, la personnalité du "
          "personnage, son alibi, son secret, ce qu'il a vu — puis une des deux "
          "consignes de camp, choisie par une seule comparaison :", "corps"),
        code("camp = CAMP_COUPABLE if suspect.nom == affaire.coupable else CAMP_INNOCENT"),
        Spacer(1, 2 * mm),
        encadre("Coupable",
                "« Tu ES le coupable. Tu mens pour te protéger, tu détournes "
                "les soupçons vers un autre suspect, mais tu ne t'accuses "
                "jamais et tu ne t'effondres pas. »", TAMPON),
        Spacer(1, 2 * mm),
        encadre("Innocent",
                "« Tu es innocent. Tu dis la vérité sur le crime, mais tu es "
                "nerveux et tu protèges ton secret. »", CARBONE),
        Spacer(1, 3 * mm),
        P("Les règles absolues du prompt de suspect", "h2"),
    ]
    elements += puces([
        "français, première personne, une à trois phrases ;",
        "reste dans la peau du personnage : jamais de mention d'IA, de jeu ou "
        "de consigne ;",
        "ne livre ni ton secret ni ce que tu as vu du premier coup ;",
        "ne contredis jamais une de tes réponses précédentes.",
    ])
    elements += [
        P("La mémoire du personnage", "h2"),
        P("Chaque suspect a <b>son propre historique</b>, séparé des autres. "
          "Quand on interroge Hélène, on ne renvoie au modèle que les échanges "
          "avec Hélène. On renvoie les <b>six derniers</b>, pas tout : le coût "
          "en jetons, et le fait qu'au-delà d'une dizaine d'échanges le modèle "
          "perd le fil de toute façon.", "corps"),
        code("def messages_suspect(affaire, suspect, historique, question):\n"
             "    messages = [{\"role\": \"system\",\n"
             "                 \"content\": systeme_suspect(affaire, suspect)}]\n"
             "    for q, r in historique[-6:]:\n"
             "        messages += [{\"role\": \"user\", \"content\": q},\n"
             "                     {\"role\": \"assistant\", \"content\": r}]\n"
             "    messages.append({\"role\": \"user\", \"content\": question})\n"
             "    return messages"),
        Spacer(1, 2 * mm),
        encadre("Aucun état côté serveur",
                "Le fournisseur est sans état. Tout l'état du jeu est dans "
                "l'objet Partie, en mémoire, côté client. Rien n'est stocké "
                "chez le fournisseur entre deux appels."),
        P("Le prompt de confrontation", "h2"),
        P("C'est le seul prompt qui reçoit l'identité du coupable. Il demande "
          "quatre à six répliques courtes, une par ligne, au format "
          "« Nom: réplique ».", "corps"),
        code("Le coupable est {coupable} — information cachée, le détective ne la connaît pas.\n"
             "\n"
             "- les deux se coupent la parole et se contredisent sur un détail précis ;\n"
             "- si le coupable est l'un des deux, il laisse échapper malgré lui un\n"
             "  détail qu'il ne pouvait connaître que s'il était sur les lieux ;\n"
             "- sinon, la contradiction est un simple malentendu et personne ne se trahit."),
        Spacer(1, 2 * mm),
        P("La dernière règle est celle qui rend la confrontation coûteuse : "
          "confronter deux innocents ne donne rien, et coûte 100 points. Le "
          "joueur doit choisir ses duels.", "corps"),
    ]
    return elements


def page_architecture(doc: Document) -> list:
    elements = [P("03 · L'ARCHITECTURE", "sur_titre"),
        P("Trois couches qui s'ignorent", "h1"),
        P("C'est la décision qui rend le projet tenable. <b>moteur.py</b> — "
          "l'objet Partie — ne connaît ni Tkinter ni HTTP. Il reçoit un "
          "<b>Fournisseur</b>, qui est un Protocol Python : trois méthodes, "
          "generer_affaire, repondre, confronter. Il ne sait pas d'où vient la "
          "réponse.", "corps"),
        code("   ui.py  ──────────►  moteur.py  ──────────►  fournisseurs.py\n"
             "  (Tkinter)            (règles)                 ├── FournisseurCloud\n"
             "   aucune règle        ni Tkinter                │      └──► llm.py ──► HTTP\n"
             "                       ni HTTP                   └── FournisseurArchive\n"
             "                                                       └──► archives.py"),
        Spacer(1, 3 * mm),
        P("Il y a deux implémentations de ce contrat : FournisseurCloud appelle "
          "la vraie API ; FournisseurArchive répond hors ligne, par "
          "correspondance de mots-clés.", "corps"),
        encadre("Le repli hors ligne n'est pas un if dans le moteur : c'est un objet",
                "On remplace le fournisseur, le moteur ne change pas d'une "
                "ligne. Conséquence concrète : 70 tests tournent en 56 "
                "millisecondes, sans fenêtre et sans réseau."),
        P("Les quatorze modules", "h2"),
    ]
    lignes = [
        ["<b>config.py</b>", "Config depuis l'environnement et .env"],
        ["<b>modele.py</b>", "Affaire, Suspect, Verdict — gelés, validés à la construction"],
        ["<b>score.py</b>", "barème isolé"],
        ["<b>prompts.py</b>", "les 3 prompts + constructeurs de messages"],
        ["<b>llm.py</b>", "client HTTP : réessais, Retry-After, disjoncteur, Usage"],
        ["<b>fournisseurs.py</b>", "FournisseurCloud / FournisseurArchive + extraction JSON"],
        ["<b>archives.py</b>", "repli hors ligne, réponses par mots-clés"],
        ["<b>moteur.py</b>", "Partie : interroger, confronter, accuser"],
        ["<b>palmares.py</b>", "top 10 persistant"],
        ["<b>executeur.py</b>", "un thread ouvrier + deux queues"],
        ["<b>theme.py</b>", "jetons de design : couleurs, polices, métriques, DPI"],
        ["<b>ui.py</b>", "vue Tkinter"],
        ["<b>__main__.py</b>", "argparse + câblage"],
        ["<b>__init__.py</b>", "version du paquet"],
    ]
    elements += [tableau(["Module", "Rôle"], lignes,
                         [40 * mm, LARGEUR_UTILE - 40 * mm]),
                 P("Le trajet d'une question", "h2"),
                 code("ui.py ──► queue de tâches ──► thread ouvrier\n"
                      "                                        │\n"
                      "                                        ▼\n"
                      "                              Partie.interroger()\n"
                      "                                        │\n"
                      "                                        ▼\n"
                      "                              Fournisseur.repondre()\n"
                      "                                        │\n"
                      "                                        ▼\n"
                      "ui.py ◄── queue de résultats ◄── after(100 ms)"),
                 Spacer(1, 2 * mm),
                 P("L'interface ne bloque jamais : elle soumet la tâche, continue "
                   "à dessiner, et récupère le résultat par la file. Tkinter "
                   "n'est touché que depuis le thread principal.", "corps")]
    return elements


def page_moteur(doc: Document) -> list:
    elements = [P("04 · LE MOTEUR", "sur_titre"),
        P("L'objet Partie", "h1"),
        P("Tout l'état d'une partie tient dans une dataclass de dix lignes. "
          "Aucune dépendance à Tkinter ni au réseau : c'est ce qui la rend "
          "testable seule.", "corps"),
        code("@dataclass\n"
             "class Partie:\n"
             "    affaire: Affaire\n"
             "    fournisseur: Fournisseur\n"
             "    questions: int = 0\n"
             "    confrontations: int = 0\n"
             "    finie: bool = False\n"
             "    verdict: Verdict | None = None\n"
             "    historique: dict[str, list[tuple[str, str]]] = field(default_factory=dict)\n"
             "    debut: float = field(default_factory=time.monotonic)"),
        Spacer(1, 2 * mm),
        P("debut utilise <b>time.monotonic</b>, pas time.time : si l'utilisateur "
          "change l'heure de Windows, la durée de la partie reste juste.",
          "corps"),
        P("Les invariants", "h2"),
    ]
    elements += puces([
        "<b>Partie finie</b> : toute action lève CoupImpossible. On ne peut pas "
        "accuser deux fois.",
        "<b>Question vide</b> : refusée avant l'appel, sans consommer de point.",
        "<b>Deux suspects identiques</b> : refusé avant de dépenser 100 points.",
        "<b>Nom inconnu</b> : KeyError levée par Affaire.suspect, avant tout "
        "appel réseau.",
    ])
    elements += [
        P("Le compteur qui se décrémente", "h2"),
        P("Le compteur est incrémenté <b>avant</b> l'appel, puis décrémenté si "
          "l'appel échoue. Ce n'est pas un détail : si on incrémentait après, "
          "deux clics rapides verraient tous les deux l'ancien compteur et "
          "l'interface afficherait un score faux.", "corps"),
        code("self.questions += 1\n"
             "try:\n"
             "    reponse = self.fournisseur.repondre(\n"
             "        self.affaire, suspect, self.historique[nom], question)\n"
             "except Exception:\n"
             "    self.questions -= 1          # une panne ne se paie jamais\n"
             "    raise\n"
             "self.historique[nom].append((question, reponse))"),
        Spacer(1, 2 * mm),
        P("L'historique est un dictionnaire indexé par nom de suspect : chaque "
          "personnage garde sa propre conversation, et le prompt n'en reçoit "
          "que la sienne.", "corps"),
        P("L'accusation", "h2"),
        code("def accuser(self, nom: str) -> Verdict:\n"
             "    self._verifier()\n"
             "    self.suspect(nom)          # nom valide ?\n"
             "    self.finie = True          # on ferme avant de calculer\n"
             "    gagne = nom == self.affaire.coupable\n"
             "    self.verdict = Verdict(\n"
             "        gagne=gagne,\n"
             "        score=bareme.calculer(self.questions, self.confrontations, gagne),\n"
             "        secondes=self.secondes,\n"
             "        coupable=self.affaire.coupable)\n"
             "    return self.verdict"),
        Spacer(1, 2 * mm),
        P("finie passe à True <b>avant</b> le calcul : même si le calcul levait "
          "une erreur, la partie resterait fermée et ne pourrait pas être "
          "accusée deux fois.", "corps"),
    ]
    return elements


def page_modele(doc: Document) -> list:
    elements = [P("05 · LE MODÈLE DU DOMAINE", "sur_titre"),
        P("Trois objets, validés à la construction", "h1"),
        P("modele.py ne dépend de rien. Il définit la forme de la donnée et "
          "refuse tout ce qui n'est pas jouable, <b>avant</b> que la partie ne "
          "commence.", "corps"),
    ]
    lignes = [
        ["<b>Suspect</b>", "nom, role, personnalite, alibi, secret, sait"],
        ["<b>Affaire</b>", "titre, lieu, victime, heure, resume, coupable + 4 suspects"],
        ["<b>Verdict</b>", "gagne, score, secondes, coupable"],
    ]
    elements += [tableau(["Classe", "Champs"], lignes,
                         [30 * mm, LARGEUR_UTILE - 30 * mm]),
                 P("Les trois sont des dataclasses <b>frozen</b> et <b>slots</b>. "
                   "Frozen : l'objet ne change plus après construction, donc il "
                   "peut traverser un thread sans lock. Slots : pas de "
                   "__dict__, moins de mémoire, et une faute de frappe sur un "
                   "nom de champ lève une erreur au lieu de créer un attribut "
                   "fantôme.", "corps"),
                 P("La validation", "h2"),
                 code("def _texte(d: dict, cle: str, ou: str) -> str:\n"
                      "    valeur = d.get(cle)\n"
                      "    if not isinstance(valeur, str) or not valeur.strip():\n"
                      "        raise AffaireInvalide(f\"{ou}.{cle} : chaîne non vide attendue\")\n"
                      "    return valeur.strip()"),
                 Spacer(1, 2 * mm),
                 P("Chaque champ passe par _texte : null, un nombre ou une "
                   "chaîne d'espaces sont refusés. Puis trois contrôles "
                   "structurels :", "corps"),
                 code("if not isinstance(brut, list) or len(brut) != 4:\n"
                      "    raise AffaireInvalide(\"affaire.suspects : 4 suspects attendus\")\n"
                      "if len(noms) != 4:\n"
                      "    raise AffaireInvalide(\"noms de suspects non distincts\")\n"
                      "if simples[\"coupable\"] not in noms:\n"
                      "    raise AffaireInvalide(\"le coupable n'est pas l'un des quatre suspects\")"),
                 Spacer(1, 2 * mm),
                 encadre("Pourquoi valider si tôt",
                         "Un modèle de langage peut rendre trois suspects, deux "
                         "noms identiques, ou un coupable qui n'existe pas. Sans "
                         "validation, le jeu casse au milieu d'une partie. Ici, "
                         "il casse avant de commencer — et le fournisseur "
                         "régénère une fois."),
                 P("Verdict, et pourquoi il est séparé", "h2"),
                 P("Verdict ne contient aucune logique : quatre valeurs. Le "
                   "calcul est dans score.py, la persistance dans palmares.py, "
                   "l'affichage dans ui.py. Si le calcul vivait dans Verdict, "
                   "la logique se retrouverait éparpillée en trois endroits.",
                   "corps"),
                 P("Le barème", "h2"),
                 code("BASE = 1000\n"
                      "COUT_QUESTION = 40\n"
                      "COUT_CONFRONTATION = 100\n"
                      "BONUS_VICTOIRE = 300\n\n"
                      "def calculer(questions, confrontations, gagne):\n"
                      "    if questions < 0 or confrontations < 0:\n"
                      "        raise ValueError(\"compteurs négatifs\")\n"
                      "    brut = BASE - COUT_QUESTION * questions - COUT_CONFRONTATION * confrontations\n"
                      "    return max(0, brut + (BONUS_VICTOIRE if gagne else 0))"),
                 Spacer(1, 2 * mm),
                 P("Deux fonctions pures, sans état : calculer pour le score "
                   "final, potentiel pour le score encore atteignable, affiché "
                   "en direct dans le bandeau.", "corps"),
                 ]
    return elements


def page_reseau(doc: Document) -> list:
    elements = [P("06 · LE RÉSEAU", "sur_titre"),
        P("Réessais, disjoncteur, sortie structurée", "h1"),
        P("Le fournisseur renvoie des 502 par intermittence. Sans protection, "
          "une mauvaise passe bloque la session entière. llm.py contient trois "
          "mécanismes indépendants.", "corps"),
    ]
    lignes = [
        ["<b>3 échecs consécutifs</b>", "disjoncteur ouvert", "pause de 45 s"],
        ["<b>502 / 503 / 504</b>", "repli exponentiel long", "base 4 au lieu de 2"],
        ["<b>400 / 401 / 403 / 404</b>", "ErreurFatale", "on n'insiste pas"],
        ["<b>429</b>", "quota atteint", "réessai"],
    ]
    elements += [tableau(["Situation", "Réaction", "Détail"], lignes,
                         [46 * mm, 46 * mm, LARGEUR_UTILE - 92 * mm]),
                 P("Le repli exponentiel", "h2"),
                 P("Trois tentatives, avec un délai qui double à chaque fois, "
                   "plus un jitter aléatoire pour éviter que plusieurs clients "
                   "retentent au même instant. Sur les 5xx, la base passe de 2 "
                   "à 4 : le fournisseur sature, il lui faut plus de temps.",
                   "corps"),
                 code("base = 4 if \"HTTP 50\" in str(erreur) else 2\n"
                      "time.sleep(base ** essai + random.uniform(0, 0.6))"),
                 P("Le disjoncteur", "h2"),
                 P("Après trois <b>appels</b> ratés — pas trois tentatives, "
                   "trois appels — le client se met en pause 45 secondes au "
                   "lieu de rester mort pour toute la session. Il redevient "
                   "utilisable tout seul.", "corps"),
                 code("def _ouvrir(self) -> None:\n"
                      "    self._repos_jusqua = time.monotonic() + self.PAUSE\n"
                      "    self._echecs = 0"),
                 Spacer(1, 2 * mm),
                 encadre("Fatal ou récupérable",
                         "Une clé invalide ou un modèle inconnu est une "
                         "ErreurFatale : on coupe, _repos_jusqua passe à "
                         "l'infini. Un 502 est récupérable : on réessaie. "
                         "Confondre les deux fait soit insister pour rien, soit "
                         "abandonner une session réparable."),
                 P("Le thread ouvrier", "h2"),
                 P("La version précédente lançait un thread par appel : rafale "
                   "de requêtes simultanées, le fournisseur répondait 429. "
                   "Maintenant les appels font la queue sur un seul thread, et "
                   "l'interface récupère les résultats par une file, toutes les "
                   "100 ms, via after() — ce qui évite de toucher à Tkinter "
                   "depuis un autre thread.", "corps"),
                 code("def _boucle(self) -> None:\n"
                      "    while True:\n"
                      "        fonction, callback, args = self._taches.get()\n"
                      "        try:\n"
                      "            self.resultats.put((callback, True, fonction(*args)))\n"
                      "        except Exception as erreur:      # remonté tel quel à l'interface\n"
                      "            self.resultats.put((callback, False, erreur))"),
                 Spacer(1, 2 * mm),
                 P("Le comptage des jetons est dans Usage : appels, entrée, "
                   "sortie. Il alimente la commande alibi cout.", "corps"),
                 Spacer(1, 3 * mm),
                 P("Trois mécanismes, trois portées : le <b>réessai</b> couvre un "
                   "appel (3 tentatives, délai doublé, jitter) ; le "
                   "<b>disjoncteur</b> couvre le client (3 appels ratés → 45 s de "
                   "pause) ; le <b>thread ouvrier</b> couvre la session (un seul "
                   "appel à la fois, file de résultats).", "corps"),
                 ]
    return elements


def page_json(doc: Document) -> list:
    elements = [P("07 · LE JSON FIABLE", "sur_titre"),
        P("Trois filets pour transformer du texte en données", "h1"),
        P("Un modèle de langage produit du texte. Un jeu a besoin de données. "
          "C'est le point le plus fragile du projet, et il a fallu trois "
          "couches indépendantes.", "corps"),
        code("1. response_format = json_schema strict   → le fournisseur contraint la sortie\n"
             "2. extraire_json()                        → 3 tentatives de récupération\n"
             "   a. le texte tel quel\n"
             "   b. le premier bloc { … } équilibré\n"
             "   c. le bloc refermé de force (réponse tronquée)\n"
             "3. Affaire.depuis_dict()                  → validation du domaine"),
        Spacer(1, 3 * mm),
        P("Filet 1 — la sortie structurée", "h3"),
        P("On envoie un schéma JSON complet dans response_format : le "
          "fournisseur contraint la génération à le respecter. C'est le mode "
          "ALIBI_JSON=schema, le seul qui marche — object est rejeté en HTTP "
          "400, et sans schéma les réponses arrivent tronquées.", "corps"),
        P("Filet 2 — la récupération", "h3"),
        P("Même avec un schéma, une réponse peut arriver coupée en plein "
          "milieu. extraire_json essaie trois choses, de la plus stricte à la "
          "plus indulgente : le texte brut, le premier bloc équilibré, puis le "
          "bloc <b>refermé de force</b>.", "corps"),
        code("def _equilibrer(texte: str) -> str:\n"
             "    \"\"\"Referme guillemets, accolades et crochets laissés ouverts par une coupure.\"\"\"\n"
             "    pile: list[str] = []\n"
             "    dans_chaine = False\n"
             "    ...\n"
             "    if dans_chaine:\n"
             "        texte += '\"'\n"
             "    fermetures = {\"{\": \"}\", \"[\": \"]\"}\n"
             "    return texte + \"\".join(fermetures[c] for c in reversed(pile))"),
        Spacer(1, 2 * mm),
        P("Si refermer ne suffit pas, on recule de virgule en virgule pour "
          "retirer la dernière paire incomplète — jusqu'à douze tentatives.",
          "corps"),
        P("Filet 3 — la validation du domaine", "h3"),
        P("Affaire.depuis_dict vérifie chaque champ, le nombre de suspects, "
          "l'unicité des noms et la présence du coupable. Sinon, on rejette et "
          "on régénère une fois — avec graine+1, pour que le décor change et "
          "que l'échec ne soit pas rejoué à l'identique.", "corps"),
        encadre("Trois couches qui ne se connaissent pas",
                "Le client HTTP ne sait pas ce qu'est une affaire. Le modèle du "
                "domaine ne sait pas ce qu'est du JSON. Chacun peut être testé "
                "et remplacé seul."),
        P("Les réglages de génération", "h2"),
        code("temperature=0.95, max_tokens=1400, schema=SCHEMA_AFFAIRE"),
        Spacer(1, 2 * mm),
        P("max_tokens=1400 parce qu'une affaire complète fait 2 500 à 3 500 "
          "caractères et que 900 jetons la coupent en plein milieu. "
          "temperature=0.95 pour l'originalité ; 0.6 pour un suspect, qui doit "
          "rester dans son personnage ; 0.8 pour une confrontation.", "corps"),
        Spacer(1, 3 * mm),
        P("Le schéma, en clair", "h2"),
        P("Sept champs obligatoires pour l'affaire, six par suspect, quatre "
          "suspects exactement. <b>additionalProperties: false</b> interdit au "
          "modèle d'inventer une clé ; <b>required</b> l'empêche d'en oublier "
          "une. C'est la seule partie du projet où le format est imposé par la "
          "machine et non par une phrase en français — et c'est précisément "
          "pour cela qu'elle tient.", "corps"),
    ]
    return elements


def page_hors_ligne(doc: Document) -> list:
    elements = [P("08 · LE MODE HORS LIGNE", "sur_titre"),
        P("Jouable sans clé et sans réseau", "h1"),
        P("Le jeu doit rester jouable sans clé API et sans réseau. C'est une "
          "contrainte qu'on s'est imposée, et elle a un effet secondaire utile : "
          "elle force l'architecture à être propre.", "corps"),
        P("La réponse par mots-clés", "h2"),
        code("def repondre_archive(suspect, question):\n"
             "    q = mots_cles(question)\n"
             "    for champ, intro in ((\"sait\",   \"Puisque vous insistez… \"),\n"
             "                         (\"alibi\",  \"Cette nuit, \"),\n"
             "                         (\"secret\", \"Ça ne regarde personne, mais… \")):\n"
             "        if len(q & mots_cles(getattr(suspect, champ))) >= 2:\n"
             "            return intro + getattr(suspect, champ)\n"
             "    return random.choice(DEFLEXIONS)"),
        Spacer(1, 2 * mm),
        P("On extrait les mots significatifs de la question — quatre lettres "
          "minimum, sans les mots vides — et on les compare aux mots du champ "
          "sait, puis alibi, puis secret. Si <b>deux mots</b> sont communs, on "
          "renvoie le champ avec une amorce de phrase. Sinon, une déflection au "
          "hasard parmi cinq.", "corps"),
        P("L'ordre sait → alibi → secret n'est pas arbitraire : sait est "
          "l'indice le plus utile au joueur, secret le plus intime. Le seuil de "
          "deux mots évite qu'une coïncidence sur un seul mot déclenche une "
          "réponse.", "corps"),
        P("Les mots vides", "h2"),
        P("Une liste figée de mots qui apparaissent dans toutes les questions — "
          "dans, avec, pour, cette, nuit, vous, votre, inspecteur, monsieur… — "
          "est retirée avant comparaison. Sans elle, l'intersection serait "
          "toujours grande et le suspect répondrait n'importe quoi.", "corps"),
        P("L'écriture atomique", "h2"),
        P("affaires_demo.json et palmares.json sont écrits par le même "
          "utilitaire. Une coupure de courant ne doit jamais laisser un JSON "
          "tronqué à la place du fichier d'origine.", "corps"),
        code("descripteur, temporaire = tempfile.mkstemp(dir=chemin.parent, suffix=\".tmp\")\n"
             "try:\n"
             "    with os.fdopen(descripteur, \"w\", encoding=\"utf-8\") as flux:\n"
             "        flux.write(texte)\n"
             "        flux.flush()\n"
             "        os.fsync(flux.fileno())        # le disque a vraiment écrit\n"
             "    os.replace(temporaire, chemin)     # remplacement atomique\n"
             "except BaseException:\n"
             "    os.unlink(temporaire)              # pas de .tmp orphelin\n"
             "    raise"),
        Spacer(1, 2 * mm),
        P("Quatre précautions : le fichier temporaire est créé dans le "
          "<b>même dossier</b> (os.replace ne traverse pas les disques), fsync "
          "force l'écriture physique, os.replace est atomique — soit l'ancien, "
          "soit le nouveau, jamais un mélange — et le temporaire est supprimé "
          "en cas d'erreur.", "corps"),
        P("La lecture tolérante", "h2"),
        P("charger() ne lève jamais : fichier absent, JSON corrompu, JSON qui "
          "n'est pas une liste, affaire invalide — chaque cas est absorbé. Une "
          "seule affaire abîmée ne doit pas priver le joueur des onze autres.",
          "corps"),
        P("Les douze affaires", "h2"),
        P("Douze affaires, quarante-huit suspects, toutes vérifiées jouables : "
          "indices distincts, coupable valide, rôles distincts. Elles couvrent "
          "douze décors différents, du conservatoire au camping hors saison.",
          "corps"),
    ]
    return elements


def page_interface(doc: Document) -> list:
    elements = [P("09 · L'INTERFACE", "sur_titre"),
        P("Le procès-verbal", "h1"),
        P("Direction visuelle : papier, copie carbone, machine à écrire, fiches "
          "cartonnées, tampon rouge. Les couleurs ne sont pas choisies à "
          "l'aveugle : elles sont échantillonnées sur les assets livrés — le "
          "papier des textures fait #E2CFBA, le carbone #C5C2BB, le rouge du "
          "tampon #AB4837.", "corps"),
    ]
    lignes = [
        ["<b>PAPIER</b>", "#E2CFBA", "papier dossier, échantillonné sur la texture"],
        ["<b>COPIE</b>", "#C5C2BB", "copie carbone"],
        ["<b>ENCRE</b>", "#23211E", "encre d'imprimerie"],
        ["<b>CARBONE</b>", "#2B4A63", "bleu carbone : la voix du joueur"],
        ["<b>TAMPON</b>", "#AB4837", "rouge du tampon AFFAIRE CLASSÉE"],
        ["<b>MACHINE</b>", "#6E6459", "gris chaud des métadonnées"],
    ]
    elements += [tableau(["Jeton", "Valeur", "Usage"], lignes,
                         [26 * mm, 24 * mm, LARGEUR_UTILE - 50 * mm], mono_col=1),
                 P("Un seul Canvas", "h2"),
                 P("Tout est dessiné dans un Canvas unique. Tkinter ne sait pas "
                   "faire de filets fins, de coins nets ni de transparence, et "
                   "les widgets natifs imposent leur propre chrome. Le prix est "
                   "un peu de géométrie ; le gain est une interface qui "
                   "ressemble à quelque chose.", "corps"),
                 P("La colonne gauche est dessinée du bas vers le haut : les "
                   "blocs ancrés en bas — palmarès, aide, boutons — sont posés "
                   "d'abord et gardent leur hauteur naturelle, les fiches "
                   "occupent ce qui reste. Dans l'autre sens, les boutons "
                   "sortaient de la fenêtre.", "corps"),
                 P("Aucune règle de jeu dans la vue", "h2"),
                 P("ui.py ne décide de rien. Il lit l'état de Partie, dessine, "
                   "et transmet les actions. Le score affiché vient de "
                   "partie.potentiel, le compteur de questions de "
                   "len(partie.historique[nom]).", "corps"),
                 P("Le DPI", "h2"),
                 P("rendre_dpi_aware() est appelé avant tk.Tk(). Sans cela, "
                   "Windows étire la fenêtre de 133 % sur un écran à 125–150 % : "
                   "le texte est flou et la fenêtre déborde de l'écran.", "corps"),
                 code("try:\n"
                      "    import ctypes\n"
                      "    ctypes.windll.shcore.SetProcessDpiAwareness(2)   # PER_MONITOR\n"
                      "except Exception:\n"
                      "    ..."),
                 P("La dégradation sans assets", "h2"),
                 P("L'interface tourne sans aucun asset : les portraits sont "
                   "remplacés par un placeholder hachuré, les polices par une "
                   "chaîne de repli (Archivo Narrow → Arial Narrow → Segoe UI). "
                   "Déposer des images dans assets/portraits/ nommées "
                   "&lt;nom du suspect&gt;.png les fait apparaître "
                   "automatiquement, sans toucher au code.", "corps"),
                 P("Aucun messagebox", "h2"),
                 P("Tout s'imprime dans le flux de la transcription : les "
                   "erreurs, les verdicts, les scènes. Une boîte de dialogue "
                   "casserait le rythme et le décor.", "corps"),
                 Spacer(1, 3 * mm),
                 P("Ce que la vue ne fait pas", "h2"),
                 P("Elle ne calcule aucun score (score.py, appelé par Partie), "
                   "ne décide pas si une question est valide (moteur.py, avant "
                   "tout appel réseau), ne choisit pas le fournisseur "
                   "(__main__.py, au démarrage), n'écrit pas le palmarès "
                   "(palmares.py, écriture atomique) et n'appelle jamais le "
                   "réseau (executeur.py, sur un thread ouvrier).", "corps"),
                 ]
    return elements


def page_interface_schema(doc: Document) -> list:
    elements = [P("09 · L'INTERFACE", "sur_titre"),
                P("La disposition de l'écran", "h1"),
                P("Un bandeau de procès-verbal en haut, deux colonnes en "
                  "dessous. La gauche porte les fiches et les actions, la "
                  "droite la transcription et la saisie.", "corps")]
    elements += [maquette_ecran(), Spacer(1, 3 * mm),
                 P("Colonne gauche : les quatre fiches, le palmarès, l'aide "
                   "contextuelle et les trois boutons. À droite : la "
                   "transcription à gouttière d'auteur, puis le champ de "
                   "saisie. Le bandeau affiche le numéro de PV, le titre de "
                   "l'affaire et quatre compteurs — potentiel, questions, "
                   "confrontations, temps.", "corps"),
                 Spacer(1, 5 * mm),
                 P("Les métriques de la vue", "h2"),
                 P("Toutes les cotes vivent dans theme.py, aucune n'est écrite "
                   "en dur dans ui.py. La fenêtre se redimensionne : les fiches "
                   "choisissent la plus grande variante de portrait qui tient "
                   "dans la hauteur disponible.", "corps"),
                 ]
    lignes = [
        ["<b>BANDEAU</b>", "96", "hauteur du bandeau de procès-verbal"],
        ["<b>COLONNE_GAUCHE</b>", "340", "position du filet vertical de séparation"],
        ["<b>GOUTTIERE</b>", "104", "colonne d'auteur dans la transcription"],
        ["<b>FICHE_L</b> / <b>FICHE_H</b>", "140 / 220", "taille nominale d'une fiche suspect"],
        ["<b>FICHE_H_MIN</b>", "148", "hauteur plancher : la fenêtre minimale y tient"],
        ["<b>PORTRAITS</b>", "172 → 88", "quatre variantes préparées au build"],
        ["<b>LARGEUR_MIN</b>", "900 × 660", "en dessous, la fenêtre refuse de rétrécir"],
    ]
    elements += [tableau(["Jeton", "Valeur", "Rôle"], lignes,
                         [46 * mm, 26 * mm, LARGEUR_UTILE - 72 * mm], mono_col=1)]
    return elements


def maquette_ecran() -> Table:
    """Schéma de l'écran, dessiné en tableaux : plus lisible qu'un ASCII art."""
    def cellule(texte, taille=9.5, gras=False, couleur=ENCRE, fond=None):
        style = ParagraphStyle("m", fontName=TITRE_GRAS if gras else TITRE,
                               fontSize=taille, leading=taille + 3.4,
                               textColor=couleur)
        return Paragraph(texte, style)

    def boite(contenu, fond=COPIE, bord=FILET_FORT, epaisseur=0.5):
        t = Table([[contenu]], colWidths=[None])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), fond),
            ("BOX", (0, 0), (-1, -1), epaisseur, bord),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return t

    interieur = LARGEUR_UTILE - 26
    bandeau = Table([[
        cellule("<b>PV N° 0042</b>", 8.5),
        cellule("<b>Le piano du troisième étage</b>", 13, True),
        cellule("POTENTIEL <b>760</b> · QUESTIONS <b>06</b> · "
                "CONFRONT. <b>00</b> · TEMPS <b>04:12</b>", 8.5, couleur=MACHINE),
    ]], colWidths=[30 * mm, 74 * mm, interieur - 104 * mm])
    bandeau.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LINEBELOW", (0, 0), (-1, -1), 1.2, FILET_FORT),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    fiches = Table([[
        boite(cellule("01<br/><b>Hélène</b><br/>piano", 8)),
        boite(cellule("02<br/><b>Bastien</b><br/>régisseur", 8)),
    ], [
        boite(cellule("03<br/><b>Nadia</b><br/>élève", 8)),
        boite(cellule("04<br/><b>Gaspard</b><br/>concierge", 8)),
    ]], colWidths=[30 * mm, 30 * mm])
    fiches.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))

    gauche = [
        cellule("FICHES", 8, couleur=MACHINE),
        Spacer(1, 3 * mm), fiches, Spacer(1, 5 * mm),
        cellule("MEILLEURS SCORES", 8, couleur=MACHINE),
        Spacer(1, 1.5 * mm),
        cellule("980  04:31  ✓  Le piano du…<br/>"
                "860  06:02  ✗  Marée noire…", 7.5),
        Spacer(1, 5 * mm),
        boite(cellule("CONFRONTER", 8.5, True), fond=PAPIER_CLAIR),
        Spacer(1, 2 * mm),
        boite(cellule("ACCUSER", 8.5, True, couleur=PAPIER_CLAIR),
              fond=ENCRE, bord=ENCRE),
    ]

    transcription = [
        cellule("TRANSCRIPTION", 8, couleur=MACHINE),
        Spacer(1, 3 * mm),
        cellule("<font color='#6E6459'>SYSTÈME</font>  L'IA invente une affaire…", 8.5),
        Spacer(1, 2.5 * mm),
        cellule("<font color='#2B4A63'>VOUS</font>  Où étiez-vous à minuit ?", 8.5),
        Spacer(1, 2.5 * mm),
        cellule("<b>HÉLÈNE</b>  Dans la salle 12, à répéter. Je ne bouge pas de "
                "là avant une heure.", 8.5),
        Spacer(1, 2.5 * mm),
        cellule("<font color='#2B4A63'>VOUS</font>  Et la clé de la salle 12 ?", 8.5),
        Spacer(1, 2.5 * mm),
        cellule("<b>HÉLÈNE</b>  Elle était sur le rebord de la fenêtre. Ce n'est "
                "pas moi qui l'ai posée là.", 8.5),
        Spacer(1, 6 * mm),
        cellule("> Pose ta question…", 8.5, couleur=MACHINE),
    ]

    corps = Table([[gauche, transcription]],
                  colWidths=[64 * mm, interieur - 64 * mm - 14])
    corps.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (1, 0), (1, 0), PAPIER_CLAIR),
        ("BOX", (1, 0), (1, 0), 0.5, FILET_FORT),
        ("LINEAFTER", (0, 0), (0, 0), 0.5, FILET),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    cadre = Table([[bandeau], [corps]], colWidths=[interieur])
    cadre.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, ENCRE),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return cadre


def page_qualite(doc: Document) -> list:
    elements = [P("10 · LA QUALITÉ", "sur_titre"),
        P("70 tests, 56 millisecondes, sans réseau", "h1"),
        P("Le découpage en couches a un prix — plus de fichiers — et un "
          "bénéfice mesurable : toute la logique de jeu se teste sans fenêtre "
          "et sans appel réseau.", "corps"),
    ]
    lignes = [
        ["<b>test_moteur.py</b>", "compteurs, pannes, accusation unique"],
        ["<b>test_llm.py</b>", "réessais, ErreurFatale, disjoncteur, Usage"],
        ["<b>test_fournisseurs.py</b>", "extraire_json : propre, noyé, tronqué"],
        ["<b>test_archives.py</b>", "lecture tolérante, écriture atomique, seuil de 2 mots"],
        ["<b>test_palmares.py</b>", "tri, limite de 10, fichier édité à la main"],
        ["<b>test_prompts.py</b>", "axes par graine, camp du coupable"],
        ["<b>test_config.py</b>", ".env qui n'écrase pas l'environnement"],
    ]
    elements += [tableau(["Fichier", "Ce qu'il vérifie"], lignes,
                         [44 * mm, LARGEUR_UTILE - 44 * mm]),
                 P("La robustesse", "h2")]
    elements += puces([
        "<b>Chemins ancrés sur le paquet</b> : le jeu démarre depuis n'importe "
        "quel dossier, y compris après pip install.",
        "<b>Écritures atomiques</b> pour affaires_demo.json et palmares.json.",
        "<b>palmares.lire valide les types</b> : un fichier édité à la main ne "
        "fait plus planter le tri.",
        "<b>--graine respecté</b> en mode archive : les tests sont "
        "déterministes.",
        "<b>Aucune dépendance externe</b> : bibliothèque standard uniquement, "
        "Tkinter inclus.",
    ])
    elements += [
        P("La distribution", "h2"),
        P("pyproject.toml, LICENSE MIT, .gitignore, .env.example. pip install . "
          "vérifié dans un venv propre : alibi, alibi archives et alibi test "
          "fonctionnent depuis un autre dossier. affaires_demo.json est embarqué "
          "dans le paquet, donc le mode hors ligne marche partout.", "corps"),
        P("Les mesures", "h2"),
    ]
    lignes = [
        ["Sortie du modèle", "~3 000 caractères", "~1 150 caractères"],
        ["Génération (médiane)", "65 s", "<b>26 s</b>"],
        ["Minimum / maximum", "38 s / 231 s", "21 s / 39 s"],
        ["Une partie complète", "—", "≈ 5 300 jetons, 5 appels"],
    ]
    elements += [tableau(["", "Avant", "Après"], lignes,
                         [52 * mm, 46 * mm, LARGEUR_UTILE - 98 * mm]),
                 Spacer(1, 2 * mm),
                 P("La correction de latence n'est pas technique, elle est "
                   "<b>rédactionnelle</b> : des limites de longueur chiffrées "
                   "dans le prompt — 45 mots pour le résumé, 20 mots par champ, "
                   "6 mots pour le rôle. La sortie est passée de 3 000 à 1 150 "
                   "caractères, et la qualité de jeu est intacte.", "corps"),
                 P("Trois modèles mesurés sur le même fournisseur", "h2")]
    lignes = [
        ["<b>claude-smart</b>", "<b>26 s</b>", "bon — retenu par défaut"],
        ["claude-fast", "27 s", "bon, un peu plus sec"],
        ["claude-frontier", "35 s", "meilleur, plus lent"],
    ]
    elements += [tableau(["Modèle", "Génération (médiane)", "Qualité"], lignes,
                         [40 * mm, 40 * mm, LARGEUR_UTILE - 80 * mm])]
    return elements


def page_limites(doc: Document) -> list:
    elements = [P("11 · LIMITES ET PISTES", "sur_titre"),
        P("Ce qui manque, honnêtement", "h1"),
        P("Le projet est complet et jouable. Ce qui reste est de la finition, "
          "pas du bloquant.", "corps"),
        P("Ce que le mode hors ligne ne sait pas faire", "h2"),
    ]
    lignes = [
        ["<b>Comprendre le sens</b>", "« Pourquoi avez-vous menti ? » ne "
                                      "contient aucun mot-clé : déflection."],
        ["<b>Se souvenir</b>", "Aucun historique : chaque question est "
                               "indépendante."],
        ["<b>Mentir</b>", "Le coupable donne le même champ que l'innocent. "
                          "Pas de mensonge."],
        ["<b>Varier</b>", "Douze affaires fixes : à la troisième partie, on les "
                          "reconnaît."],
    ]
    elements += [tableau(["Limite", "Conséquence"], lignes,
                         [42 * mm, LARGEUR_UTILE - 42 * mm]),
                 Spacer(1, 2 * mm),
                 P("Ce n'est pas grave : l'archive est un <b>repli</b>. "
                   "L'expérience d'origine est le cloud, où l'IA comprend, se "
                   "souvient et ment.", "corps"),
                 P("Les chantiers restants", "h2")]
    lignes = [
        ["1", "Assets graphiques", "2 h", "la finition visuelle"],
        ["2", "Écran de chargement", "3 h", "26 s d'attente muette reste long"],
        ["3", "Dépôt git", "15 min", "la sécurité du code"],
        ["4", "Finitions", "2 h", "journal de debug, difficulté variable"],
    ]
    elements += [tableau(["#", "Chantier", "Effort", "Valeur"], lignes,
                         [8 * mm, 52 * mm, 20 * mm, LARGEUR_UTILE - 80 * mm]),
                 P("Les trois règles à ne pas casser", "h2")]
    elements += puces([
        "<b>Ne pas ajouter de dépendance externe.</b> La bibliothèque standard "
        "seule est ce qui rend le projet installable partout et testable sans "
        "réseau.",
        "<b>Ne pas mettre la logique de jeu dans ui.py.</b> Le moteur est "
        "testable parce qu'il ignore Tkinter.",
        "<b>Ne pas committer .env.</b> La clé a circulé en clair dans une "
        "conversation : la régénérer avant toute publication.",
    ])
    elements += [P("La dépendance au fournisseur", "h2"),
                 P("Le jeu n'a pas de modèle à lui : il loue celui d'une API. "
                   "C'est ce qui lui donne sa qualité et c'est aussi sa "
                   "fragilité. Une partie complète coûte environ 5 300 jetons "
                   "et cinq appels ; sans réseau, il ne reste que les douze "
                   "affaires embarquées.", "corps")]
    lignes = [
        ["<b>L'API change de contrat</b>", "le mode cloud tombe, l'archive prend le relais"],
        ["<b>La clé expire</b>", "message dans le flux, bascule proposée"],
        ["<b>Le fournisseur tombe</b>", "disjoncteur 45 s, puis repli hors ligne"],
        ["<b>Le coût par partie</b>", "≈ 5 300 jetons, cinq appels, 26 s"],
    ]
    elements += [tableau(["Si…", "Alors"], lignes,
                         [58 * mm, LARGEUR_UTILE - 58 * mm]),
                 Spacer(1, 4 * mm),
                 P("Ce que le projet démontre", "h2")]
    lignes = [
        ["<b>Zéro dépendance</b>", "pas de framework ni de client HTTP tiers",
         "installable partout, testable sans réseau"],
        ["<b>Trois couches</b>", "quatorze modules au lieu de trois",
         "70 tests en 56 ms, chaque pièce remplaçable"],
        ["<b>Le prompt comme mécanique</b>", "la règle de jeu n'est pas dans le code",
         "elle se règle sans toucher au Python"],
    ]
    elements += [tableau(["Choix", "Ce qu'il coûte", "Ce qu'il rapporte"], lignes,
                         [40 * mm, 62 * mm, LARGEUR_UTILE - 102 * mm])]
    return elements


def page_annexes(doc: Document) -> list:
    elements = [P("12 · ANNEXES", "sur_titre"),
        P("Commandes, configuration, arborescence", "h1"),
        P("Les commandes", "h2"),
        code("python -m alibi                 # jouer (cloud, repli archives si la clé manque)\n"
             "python -m alibi archives        # hors ligne, sans clé\n"
             "python -m alibi test            # autotests\n"
             "python -m alibi generer --nombre 3\n"
             "python -m alibi cout"),
        Spacer(1, 2 * mm),
        P("Après pip install ., les mêmes commandes existent sous le nom alibi.",
          "corps"),
        P("La configuration", "h2"),
        P("Copier .env.example en .env et y mettre la clé. Le fichier est lu au "
          "démarrage et ne remplace jamais une variable déjà posée dans "
          "l'environnement.", "corps"),
        code("ALIBI_CLE=...\n"
             "ALIBI_URL=https://api.zaino-ai.com/v1\n"
             "ALIBI_MODELE=claude-smart\n"
             "ALIBI_TIMEOUT=180\n"
             "ALIBI_JSON=schema"),
        Spacer(1, 2 * mm),
        P("Toute API compatible OpenAI (/chat/completions) convient. Le mode "
          "ALIBI_JSON=schema est le seul qui fonctionne : object est rejeté par "
          "le fournisseur (HTTP 400) et aucun produit des réponses tronquées.",
          "corps"),
        P("L'arborescence", "h2"),
        code("alibi/\n"
             "  __init__.py      version du paquet\n"
             "  __main__.py      argparse + câblage\n"
             "  config.py        Config depuis l'environnement et .env\n"
             "  modele.py        Affaire, Suspect, Verdict\n"
             "  score.py         barème isolé\n"
             "  prompts.py       les 3 prompts\n"
             "  llm.py           client HTTP\n"
             "  fournisseurs.py  Cloud / Archive + extraction JSON\n"
             "  archives.py      repli hors ligne\n"
             "  moteur.py        Partie\n"
             "  palmares.py      top 10 persistant\n"
             "  executeur.py     thread ouvrier\n"
             "  theme.py         jetons de design\n"
             "  ui.py            vue Tkinter\n"
             "  affaires_demo.json   12 affaires de secours\n"
             "tests/             70 tests, 7 fichiers\n"
             "assets/            portraits, textures, icônes, logo\n"
             "maquette/          référence HTML + prompts d'assets"),
        Spacer(1, 2 * mm),
        P("Par où commencer la lecture", "h2"),
        P("Dans cet ordre, chaque fichier se lit sans le suivant : "
          "<b>modele.py</b> (la forme de la donnée), <b>score.py</b> (deux "
          "fonctions pures), <b>moteur.py</b> (la partie), "
          "<b>fournisseurs.py</b> (le contrat et ses deux implémentations), "
          "<b>llm.py</b> (le réseau), <b>ui.py</b> (la vue, qui ne décide de "
          "rien).", "corps"),
        Spacer(1, 3 * mm),
        encadre("Le mot de la fin",
                "Un jeu dont l'adversaire est généré, construit sur trois "
                "couches qui s'ignorent, testé sans réseau, et jouable même "
                "quand l'API ne répond pas."),
    ]
    return elements


SECTIONS = [
    ("01 · Le concept", page_concept),
    ("02 · L'idée centrale", page_asymetrie),
    ("02 · L'idée centrale", page_prompts),
    ("03 · L'architecture", page_architecture),
    ("04 · Le moteur", page_moteur),
    ("05 · Le modèle du domaine", page_modele),
    ("06 · Le réseau", page_reseau),
    ("07 · Le JSON fiable", page_json),
    ("08 · Le mode hors ligne", page_hors_ligne),
    ("09 · L'interface", page_interface),
    ("09 · L'interface", page_interface_schema),
    ("10 · La qualité", page_qualite),
    ("11 · Limites et pistes", page_limites),
    ("12 · Annexes", page_annexes),
]


def construire() -> Path:
    doc = Document(str(SORTIE), title="ALIBI — dossier de projet",
                   author="ALIBI", subject="Jeu de déduction dont l'adversaire est généré",
                   creator="outils/presentation.py")
    doc.addPageTemplates([
        PageTemplate(id="couverture", frames=[Frame(
            MARGE, MARGE, LARGEUR_UTILE, HAUTEUR - 2 * MARGE, id="c",
            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)]),
        PageTemplate(id="page", frames=[Frame(
            MARGE, MARGE, LARGEUR_UTILE, HAUTEUR - 2 * MARGE, id="p",
            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)],
            onPageEnd=doc._habillage),
    ])
    histoire = []
    histoire += page_couverture(doc)
    histoire.append(NextPageTemplate("page"))
    histoire.append(PageBreak())
    histoire.append(Section(doc, "Sommaire"))
    histoire += page_sommaire(doc)
    for section, fabrique in SECTIONS:
        histoire.append(PageBreak())
        histoire.append(Section(doc, section))
        histoire += fabrique(doc)
    doc.build(histoire)
    return SORTIE


if __name__ == "__main__":
    chemin = construire()
    print(f"écrit : {chemin} ({chemin.stat().st_size // 1024} Ko)")
    sys.exit(0)

