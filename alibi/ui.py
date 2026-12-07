"""Vue Tkinter. Aucune règle de jeu ici : tout passe par Partie.

Tout est dessiné dans un Canvas unique : Tkinter ne sait pas faire de filets
fins, de coins nets ni de transparence, et les widgets natifs imposent leur
propre chrome. Le prix est un peu de géométrie ; le gain est une interface qui
ressemble vraiment à un dossier d'enquête.

Direction « le procès-verbal ». Jetons dans theme.py, primitives dans rendu.py.

Disposition
-----------
    ┌──────────────────────────────────────────────────────────────┐
    │ bande kraft : ALIBI │ N° PV │ titre │ potentiel questions…  │
    ├──────────────────────────────┬───────────────────────────────┤
    │ FICHES          4 SUSPECTS   │ TRANSCRIPTION      VICTIME    │
    │ ┌────┐ ┌────┐                │  SYSTÈME  L'IA invente…       │
    │ │ 01 │ │ 02 │                │  VOUS     Pourquoi la clé…    │
    │ └────┘ └────┘                │  HÉLÈNE   Je ne sais pas…     │
    │ ┌────┐ ┌────┐                │                               │
    │ │ 03 │ │ 04 │                ├───────────────────────────────┤
    │ └────┘ └────┘                │ > Pose ta question…  [ENVOYER]│
    │ [CONFRONTER] [ACCUSER]       │                               │
    │ [NOUVELLE AFFAIRE]           │                               │
    │ aide · palmarès              │                               │
    └──────────────────────────────┴───────────────────────────────┘
"""
from __future__ import annotations

import queue
import time
import tkinter as tk
from typing import Callable

from . import palmares, rendu, theme
from .executeur import Executeur
from .fournisseurs import Fournisseur
from .modele import Affaire
from .moteur import Partie

COULEURS_AUTEUR = {"vous": theme.CARBONE, "suspect": theme.ENCRE,
                   "scene": theme.MACHINE, "systeme": theme.MACHINE,
                   # TAMPON ne fait que 3,18:1 sur la copie carbone : réservé
                   # aux aplats et aux filets, le texte du verdict prend la
                   # variante assombrie (4,54:1).
                   "verdict": theme.TAMPON_FONCE}

HAUTEUR_BOUTON = 30
ECART_BOUTON = 6
HAUTEUR_CHAMP = 46


class Application:
    def __init__(self, racine: tk.Tk, fournisseur: Fournisseur,
                 fabrique: Callable[[], Affaire]):
        self.racine = racine
        self.fournisseur = fournisseur
        self.fabrique = fabrique
        self.executeur = Executeur()
        self.partie: Partie | None = None
        self.occupe = False
        self.selection: list[str] = []
        self._polices = theme.polices(racine)
        self._lignes: list[tuple[str, str, str]] = []   # (auteur, texte, tag)
        self._defilement = 0
        self._hauteur_contenu = 0
        self._hauteur_zone = 0
        self._construire()
        self.racine.after(100, self._pomper)
        self.racine.after(1000, self._tic)
        self.nouvelle_partie()

    # ==================================================================
    # construction
    # ==================================================================
    def _construire(self) -> None:
        self.racine.title("ALIBI — le coupable est dans la pièce")
        self.racine.geometry(theme.geometrie(self.racine))
        self.racine.minsize(theme.LARGEUR_MIN, theme.HAUTEUR_MIN)
        self.racine.configure(bg=theme.PAPIER)

        self.toile = rendu.Toile(self.racine, width=theme.LARGEUR_DEFAUT,
                                 height=theme.HAUTEUR_DEFAUT)
        self.toile.pack(fill="both", expand=True)
        self.toile.lier("<Configure>", self._redessiner)
        self.toile.lier("<Button-1>", self._clic)
        self.toile.lier("<Motion>", self._survol)
        self.toile.lier("<MouseWheel>", self._molette)

        # Le champ de saisie est un vrai `tk.Entry`, placé hors de la fenêtre.
        # Le Canvas en dessine le contenu ; l'Entry, lui, apporte gratuitement
        # ce qu'un accumulateur de caractères ne savait pas faire : collage
        # (Ctrl+V), flèches, sélection, Home/End, annuler, et l'IME des
        # claviers non latins. Le dessin reste entièrement sous notre contrôle.
        self._saisie = tk.Entry(self.racine, bd=0, highlightthickness=0,
                                bg=theme.PAPIER, fg=theme.ENCRE,
                                insertbackground=theme.ENCRE,
                                font=self._polices.corps)
        self._saisie.place(x=-2000, y=-2000, width=200, height=24)
        self._saisie.bind("<KeyRelease>", self._saisie_changee)
        self._saisie.bind("<Return>", lambda _: self.envoyer())
        self._saisie.bind("<Escape>", self._echapper)
        # Le transcript se feuillette au clavier comme à la molette. PageUp et
        # PageDown sont libres dans un Entry d'une ligne ; Home et End, non —
        # ils déplacent le curseur du texte, et les détourner casserait la
        # saisie. Le début et la fin de la feuille passent donc par Ctrl.
        self._saisie.bind("<Prior>", lambda _: self._defiler(-1))
        self._saisie.bind("<Next>", lambda _: self._defiler(1))
        self._saisie.bind("<Control-Home>", lambda _: self._defiler("debut"))
        self._saisie.bind("<Control-End>", lambda _: self._defiler("fin"))
        self._saisie.focus_set()
        self._dernier_etat = ("", "0")

        self._curseur_visible = True
        self._zones: list[tuple[int, int, int, int, str]] = []   # cliquables
        self._survol_cle: str | None = None
        # instant du début de la génération, pour le compteur d'attente
        self._generation: float | None = None
        # graine de l'ambiance affichée pendant la génération
        self._graine_ambiance = 0

    # ==================================================================
    # dessin
    # ==================================================================
    def _redessiner(self, _=None, taille: tuple[int, int] | None = None) -> None:
        """Redessine tout. `taille` force les dimensions, pour les tests.

        Sans ce paramètre, un test ne peut pas dessiner : `winfo_width()`
        renvoie 1 tant que la fenêtre n'est pas mappée, et la vue sort
        aussitôt. Le forcer permet de vérifier la géométrie sans afficher
        de fenêtre.
        """
        if taille is None:
            largeur = self.toile.canvas.winfo_width()
            hauteur = self.toile.canvas.winfo_height()
        else:
            largeur, hauteur = taille
        if largeur < 100 or hauteur < 100:
            return
        self._zones.clear()
        self.toile.effacer()
        self._dessiner_fond(largeur, hauteur)
        self._dessiner_bandeau(largeur)
        self._dessiner_colonne(hauteur)
        self._dessiner_dossier(largeur, hauteur)

    def _dessiner_fond(self, largeur: int, hauteur: int) -> None:
        """Papier dossier en fond, copie carbone sur la zone de transcription."""
        fond = self.toile.image(theme.texture("fond_papier"))
        if fond is not None:
            self.toile.canvas.create_image(0, 0, image=fond, anchor="nw")
        else:
            self.toile.rect(0, 0, largeur, hauteur, theme.PAPIER)

    def _dessiner_bandeau(self, largeur: int) -> None:
        p = self.partie
        marge = theme.MARGE
        haut = theme.BANDEAU

        # bande kraft : la chemise du dossier
        bande = self.toile.image(theme.element_ui("bande_kraft"))
        if bande is not None:
            self.toile.canvas.create_image(0, 0, image=bande, anchor="nw")
        else:
            self.toile.rect(0, 0, largeur, haut, theme.KRAFT)
        self.toile.filet(0, haut - 1, largeur, haut - 1, theme.FILET_FORT, 2)

        # wordmark, à gauche
        marque = self.toile.image(theme.logo("alibi_marque"))
        if marque is not None:
            self.toile.canvas.create_image(marge, (haut - marque.height()) // 2,
                                           image=marque, anchor="nw")
            x = marge + marque.width() + 20
        else:
            self.toile.texte(marge, 20, "ALIBI", self._polices.titre,
                             theme.ENCRE)
            x = marge + 90

        # filet vertical après le wordmark
        self.toile.filet(x - 10, 22, x - 10, haut - 22, theme.FILET_FORT)

        # numéro de procès-verbal
        self.toile.texte(x, 20, "PROCÈS-VERBAL", self._polices.etiquette,
                         theme.SUR_KRAFT)
        numero = "N° 0000"
        if p:
            empreinte = sum(ord(c) * (i + 1) for i, c in enumerate(p.affaire.titre))
            numero = f"N° {empreinte % 9000 + 1000:04d}"
        self.toile.texte(x, 36, numero, self._polices.chiffre, theme.ENCRE)

        # titre de l'affaire : placé après la largeur réelle du numéro, pas
        # après une constante — « N° 5185 » et « N° 1000 » n'ont pas la même
        # largeur, et le titre chevauchait le numéro.
        x_titre = x + self.toile.largeur_texte(numero, self._polices.chiffre) + 22
        self.toile.filet(x_titre - 11, 26, x_titre - 11, haut - 26, theme.FILET)
        titre = p.affaire.titre if p else ""
        place_titre = largeur - marge - 4 * 92 - x_titre
        if titre and place_titre > 80:
            titre = self.toile.tronquer(titre, self._polices.titre, place_titre)
            self.toile.texte(x_titre, 34, titre, self._polices.titre, theme.ENCRE)

        # statistiques, alignées à droite
        stats = [("POTENTIEL", str(p.potentiel) if p else "—", theme.CARBONE),
                 ("QUESTIONS", f"{p.questions:02d}" if p else "00", theme.ENCRE),
                 ("CONFRONT.", f"{p.confrontations:02d}" if p else "00", theme.ENCRE),
                 ("TEMPS", f"{p.secondes // 60:02d}:{p.secondes % 60:02d}" if p
                  else "00:00", theme.ENCRE)]
        x_stat = largeur - marge
        for libelle, valeur, couleur in reversed(stats):
            self.toile.texte(x_stat, 20, libelle, self._polices.etiquette,
                             theme.SUR_KRAFT, ancre="ne")
            self.toile.texte(x_stat, 36, valeur, self._polices.chiffre, couleur,
                             ancre="ne")
            x_stat -= 92

    # ------------------------------------------------------------------
    # colonne gauche
    # ------------------------------------------------------------------
    def _dessiner_colonne(self, hauteur: int) -> None:
        """Colonne gauche, dessinée du bas vers le haut.

        Les blocs ancrés en bas (palmarès, aide, boutons) sont posés d'abord :
        ils gardent leur hauteur naturelle, et les fiches occupent ce qui
        reste. Dans l'autre sens, les boutons sortaient de la fenêtre.
        """
        marge = theme.MARGE
        largeur = theme.COLONNE_GAUCHE - 2 * marge
        bas = hauteur - 14

        # --- palmarès, tout en bas. Le titre est tronqué à la largeur de la
        # colonne : à 14 caractères fixes il débordait sur le bord. La hauteur
        # est mesurée, pas supposée : Courier New 9 fait 17 px de ligne, pas 12.
        entrees = palmares.lire()[:3]
        lignes = ["MEILLEURS SCORES"]
        for e in entrees:
            # le préfixe est mesuré, pas estimé : à 74 px fixes le titre
            # débordait de la colonne sur le dossier
            prefixe = (f"{e['score']:>4}  {e['secondes']:>3}s  "
                       f"{'✓' if e['gagne'] else '✗'}  ")
            place = largeur - self.toile.largeur_texte(prefixe, self._polices.petit)
            lignes.append(prefixe + self.toile.tronquer(
                e["titre"], self._polices.petit, place))
        if not entrees:
            lignes.append("(aucune partie)")
        texte_palmares = "\n".join(lignes)
        hauteur_palmares = self.toile.hauteur_texte(
            texte_palmares, self._polices.petit, largeur)
        self.toile.texte(marge, bas - hauteur_palmares, texte_palmares,
                         self._polices.petit, theme.MACHINE)
        bas -= hauteur_palmares + 10

        # --- aide contextuelle
        texte_aide = self._texte_aide()
        hauteur_aide = self.toile.hauteur_texte(texte_aide, self._polices.petit,
                                                largeur)
        self.toile.texte(marge, bas - hauteur_aide, texte_aide,
                         self._polices.petit, theme.MACHINE, largeur=largeur)
        bas -= hauteur_aide + 12

        # --- boutons
        bas = self._dessiner_boutons(marge, bas, largeur)

        # --- fiches, dans l'espace restant
        haut_dispo = theme.BANDEAU + 34
        self.toile.texte(marge, theme.BANDEAU + 8, "FICHES",
                         self._polices.etiquette, theme.MACHINE)
        if self.partie:
            self.toile.texte(marge + largeur, theme.BANDEAU + 8,
                             f"{len(self.partie.affaire.suspects)} SUSPECTS",
                             self._polices.petit, theme.ENCRE, ancre="ne")
        self.toile.filet(marge, theme.BANDEAU + 24, marge + largeur,
                         theme.BANDEAU + 24, theme.FILET)

        if not self.partie:
            # Pendant la génération, la place des fiches reste vide : on y
            # pose une illustration d'ambiance plutôt qu'un grand vide de
            # papier. Elle est choisie par le titre de l'affaire précédente
            # quand il y en a une, sinon au hasard mais de façon stable.
            self._dessiner_ambiance(marge, haut_dispo, largeur,
                                    bas - haut_dispo)
            return

        # deux rangées de deux fiches : la hauteur s'adapte à la place
        place = bas - haut_dispo - theme.ECART_FICHE
        hauteur_fiche = max(theme.FICHE_H_MIN,
                            min(theme.FICHE_H, place // 2))
        for index, suspect in enumerate(self.partie.affaire.suspects):
            colonne = index % 2
            ligne = index // 2
            x = marge + colonne * (theme.FICHE_L + theme.ECART_FICHE)
            haut = haut_dispo + ligne * (hauteur_fiche + theme.ECART_FICHE)
            self._dessiner_fiche(x, haut, index + 1, suspect, hauteur_fiche)

    def _dessiner_ambiance(self, x: int, y: int, largeur: int,
                           hauteur: int) -> None:
        """Illustration du lieu, pendant que l'IA invente l'affaire.

        Les six ambiances livrées sont des vues de lieux vides, une seule
        source de lumière froide. Elles ne sont pas décoratives : elles
        disent « une affaire se prépare » là où la colonne serait vide.
        """
        if hauteur < 120:
            return
        chemin = theme.ambiance(self._graine_ambiance)
        image = self.toile.image(chemin)
        if image is None:
            return
        # l'image est 320 × 200 : on la centre dans la colonne, sans
        # l'étirer (Tkinter ne sait pas redimensionner)
        largeur_image = min(image.width(), largeur)
        gauche = x + (largeur - largeur_image) // 2
        haut = y + 8
        self.toile.canvas.create_image(gauche, haut, image=image, anchor="nw")
        self.toile.rect(gauche, haut, gauche + image.width(),
                        haut + image.height(), None, theme.FILET_FORT)
        legende = "Le lieu du crime"
        self.toile.texte(x + largeur // 2, haut + image.height() + 8,
                         legende, self._polices.petit, theme.MACHINE,
                         ancre="n")

    def _texte_aide(self) -> str:
        choisies = self.selection
        if len(choisies) == 1:
            return (f"{choisies[0]} sélectionné. Pose une question, ou "
                    f"choisis-en un second pour confronter.")
        if len(choisies) == 2:
            return (f"{choisies[0]} face à {choisies[1]}. "
                    f"« Confronter » coûte 100 points.")
        return ("Sélectionne une fiche pour l'interroger, deux pour "
                "les confronter.")

    def _dessiner_fiche(self, x: int, y: int, numero: int, suspect,
                        hauteur: int = theme.FICHE_H) -> None:
        choisie = suspect.nom in self.selection
        survolee = self._survol_cle == f"fiche:{suspect.nom}"
        largeur = theme.FICHE_L

        # carton : ombre dure quand la fiche est sélectionnée
        if choisie:
            self.toile.rect(x + 3, y + 3, x + largeur + 3, y + hauteur + 3,
                            theme.FILET_FORT)
        self.toile.rect(x, y, x + largeur, y + hauteur,
                        theme.COPIE_CLAIR if survolee else theme.COPIE,
                        theme.TAMPON if choisie else theme.FILET_FORT,
                        2 if choisie else 1)

        # Deux régimes. Au-dessus de FICHE_H_DEUX_LIGNES, la fiche est une
        # photo pleine largeur avec son étiquette de papier dessous. En
        # dessous — c'est-à-dire à la taille minimale de fenêtre — le portrait
        # n'a plus que 72 px : on prend le bandeau cadré sur les yeux, et le
        # nom passe à côté plutôt que dessous.
        avec_photo = hauteur >= theme.FICHE_H_DEUX_LIGNES
        if avec_photo:
            bloc = theme.BLOC_TEXTE_FICHE
            hauteur_portrait = max(40, hauteur - bloc)
            portrait = theme.portrait(suspect.nom, hauteur_portrait,
                                      rang=numero - 1)
            image = self.toile.image(portrait)
            if image is not None:
                self.toile.poser_image(x + 1, y + 1, portrait)
                hauteur_portrait = image.height()
            else:
                self._portrait_absent(x + 1, y + 1, largeur - 2, hauteur_portrait)
            # L'étiquette de papier commence là où finit le portrait : la
            # variante choisie peut être plus courte que la place disponible,
            # et une bande de carton gris restait visible sous le visage.
            haut_etiquette = min(y + 1 + hauteur_portrait, y + hauteur - bloc)
            self.toile.rect(x + 1, haut_etiquette, x + largeur - 1,
                            y + hauteur - 1, theme.PAPIER)
        else:
            self._fiche_courte(x, y, numero, suspect, hauteur)

        # numéro sur étiquette
        self.toile.rect(x + 5, y + 5, x + 27, y + 21, theme.PAPIER)
        self.toile.texte(x + 8, y + 7, f"{numero:02d}", self._polices.petit,
                         theme.ENCRE)

        # point rouge de sélection
        if choisie:
            self.toile.ovale(x + largeur // 2 - 4, y - 4,
                             x + largeur // 2 + 4, y + 4, theme.TAMPON)

        # nom et rôle, ancrés au bas du carton — pas sous le portrait. La
        # variante d'image choisie peut être plus courte que la place
        # disponible ; ancrer sur le bas évite que le rôle soit rogné.
        #
        # Le rôle est mesuré, pas supposé : une affaire générée peut en
        # inventer un de trois lignes, et le nom doit alors remonter d'autant.
        # Le bloc est ancré par le bas (ancre « sw »), donc il ne déborde
        # jamais du carton.
        if avec_photo:
            # « Bibliothécaire en chef du fonds ancien » mesure 176 px pour
            # 146 px utiles : sur une ligne, un rôle sur trois était tronqué.
            # Deux lignes au plus : au-delà, le bloc mangerait le portrait.
            hauteur_role = self.toile.hauteur_texte(
                suspect.role, self._polices.role, largeur - 14)
            if hauteur_role > bloc - 24:
                role = self.toile.tronquer(suspect.role, self._polices.role,
                                           largeur - 14)
                self.toile.texte(x + 7, y + hauteur - 6, role,
                                 self._polices.role, theme.MACHINE, ancre="sw")
                hauteur_role = 16
            else:
                self.toile.texte(x + 7, y + hauteur - 6, suspect.role,
                                 self._polices.role, theme.MACHINE,
                                 ancre="sw", largeur=largeur - 14)
            self.toile.texte(x + 7, y + hauteur - 6 - hauteur_role - 2,
                             self.toile.tronquer(suspect.nom, self._polices.nom,
                                                 largeur - 14),
                             self._polices.nom, theme.ENCRE, ancre="sw")

        # compteur de questions, en haut à droite du carton, sur une étiquette
        # de papier. Posé sur la ligne du nom, il mangeait la largeur utile et
        # tronquait « Hélène Mauvoisin ».
        questions = 0
        if self.partie:
            questions = len(self.partie.historique.get(suspect.nom, []))
        self.toile.rect(x + largeur - 34, y + 5, x + largeur - 5, y + 21,
                        theme.PAPIER)
        if questions <= 5:
            # cinq traits, comme un décompte au crayon sur un carton
            for i in range(5):
                couleur = theme.CARBONE if i < questions else theme.JAUGE_ETEINTE
                self.toile.rect(x + largeur - 31 + i * 5, y + 11,
                                x + largeur - 28 + i * 5, y + 17, couleur)
        else:
            # au-delà de cinq, les traits mentiraient : on écrit le nombre.
            # Le jeu ne plafonne pas les questions, seulement le score.
            self.toile.texte(x + largeur - 19, y + 7, str(questions),
                             self._polices.petit, theme.CARBONE, ancre="n")

        self._zones.append((x, y, x + largeur, y + hauteur,
                            f"fiche:{suspect.nom}"))

    def _fiche_courte(self, x: int, y: int, numero: int, suspect,
                      hauteur: int) -> None:
        """Fiche compacte : bandeau photo à gauche, nom et rôle à droite.

        À la taille minimale de fenêtre, le carton ne fait que 112 px de haut.
        Une photo pleine largeur n'y laisserait qu'une bande de 72 px, et un
        recadrage par le haut ne montrait que du front. Le bandeau est donc
        cadré sur les yeux, et le texte passe à côté.
        """
        largeur = theme.FICHE_L
        hauteur_bandeau = min(72, hauteur - 2)
        bandeau = theme.bandeau(suspect.nom, rang=numero - 1)
        image = self.toile.image(bandeau)
        if image is not None:
            self.toile.poser_image(x + 1, y + 1, bandeau)
        else:
            self._portrait_absent(x + 1, y + 1, largeur - 2, hauteur_bandeau)
        # étiquette de papier sous le bandeau, jusqu'au bas du carton
        haut_etiquette = y + 1 + hauteur_bandeau
        if haut_etiquette < y + hauteur - 1:
            self.toile.rect(x + 1, haut_etiquette, x + largeur - 1,
                            y + hauteur - 1, theme.PAPIER)
        # nom et rôle, centrés dans la bande de papier restante
        place = y + hauteur - 1 - haut_etiquette
        haut = haut_etiquette + max(4, (place - 36) // 2)
        nom = self.toile.tronquer(suspect.nom, self._polices.nom, largeur - 14)
        self.toile.texte(x + 7, haut, nom, self._polices.nom, theme.ENCRE)
        role = self.toile.tronquer(suspect.role, self._polices.role,
                                   largeur - 14)
        self.toile.texte(x + 7, haut + 20, role, self._polices.role,
                         theme.MACHINE)

    def _portrait_absent(self, x: int, y: int, largeur: int, hauteur: int) -> None:
        """Placeholder hachuré : le jeu tourne sans assets."""
        self.toile.rect(x, y, x + largeur, y + hauteur, theme.PLACEHOLDER)
        for i in range(0, largeur, 7):
            self.toile.filet(x + i, y, x + i, y + hauteur,
                             theme.PLACEHOLDER_TRAIT)
        cx = x + largeur // 2
        self.toile.ovale(cx - 26, y + hauteur // 5, cx + 26, y + hauteur // 5 + 52,
                         theme.PLACEHOLDER_FORME)
        self.toile.ovale(cx - 44, y + hauteur // 2, cx + 44, y + hauteur + 40,
                         theme.PLACEHOLDER_FORME)

    def _dessiner_boutons(self, x: int, bas: int, largeur: int) -> int:
        """Trois boutons empilés, du bas vers le haut. Renvoie le haut du bloc."""
        for cle, libelle, principal in (("nouvelle", "Nouvelle affaire", False),
                                        ("accuser", "Accuser", True),
                                        ("confronter", "Confronter", False)):
            haut = bas - HAUTEUR_BOUTON
            survole = self._survol_cle == f"bouton:{cle}"
            if principal:
                # filet double : un cadre d'encre, un second filet à 3 px.
                # Le fond reste papier — un aplat d'encre rendait le libellé
                # illisible, encre sur encre.
                self.toile.rect(x, haut, x + largeur, bas,
                                theme.ENCRE if survole else theme.PAPIER,
                                theme.ENCRE, 2)
                self.toile.rect(x + 4, haut + 4, x + largeur - 4, bas - 4,
                                None, theme.SUR_ENCRE if survole else theme.ENCRE)
                couleur = theme.SUR_ENCRE if survole else theme.ENCRE
            else:
                self.toile.rect(x, haut, x + largeur, bas,
                                theme.ENCRE if survole else "",
                                theme.FILET_FORT)
                couleur = theme.SUR_ENCRE if survole else theme.ENCRE
            self.toile.texte(x + largeur // 2, haut + HAUTEUR_BOUTON // 2,
                             libelle.upper(), self._polices.bouton, couleur,
                             ancre="center")
            self._zones.append((x, haut, x + largeur, bas, f"bouton:{cle}"))
            bas = haut - ECART_BOUTON
        return bas

    # ------------------------------------------------------------------
    # dossier de droite
    # ------------------------------------------------------------------
    def _dessiner_dossier(self, largeur: int, hauteur: int) -> None:
        """Feuille de transcription, en-tête et champ de saisie.

        L'ordre de dessin fait le découpage : les lignes sont posées sans
        limite, puis deux bandes opaques de la couleur du papier recouvrent
        ce qui dépasse en haut et en bas. Tkinter n'a pas de région de
        découpe ; c'est la seule façon d'obtenir un vrai défilement, sans
        trou au début de la feuille.
        """
        gauche = theme.COLONNE_GAUCHE
        droite = largeur - theme.MARGE
        haut = theme.BANDEAU + 8
        bas = hauteur - 14
        zone_haut = haut + 44
        zone_bas = bas - HAUTEUR_CHAMP - 8

        # Le tampon de verdict occupe une bande réservée au bas de la feuille.
        # Posé en surimpression, il recouvrait la ligne de verdict — « Raté :
        # le coupable était Ga. » — et le joueur ne lisait pas le nom.
        tampon = None
        if self.partie and self.partie.finie:
            tampon = self._image_tampon()
            if tampon is not None:
                zone_bas -= tampon.height() + 12

        # filet vertical de séparation entre colonne et dossier
        self.toile.filet(gauche - 14, haut, gauche - 14, bas, theme.FILET_FORT)

        # feuille de copie carbone
        self.toile.rect(gauche, haut, droite, bas, theme.COPIE, theme.FILET_FORT)

        # --- lignes, dessinées sans limite
        self._dessiner_transcription(gauche + 16, zone_haut, droite - 16, zone_bas)

        # --- bandes de découpe : en-tête et champ de saisie
        self.toile.rect(gauche + 1, haut + 1, droite - 1, zone_haut, theme.COPIE)
        self.toile.rect(gauche + 1, zone_bas, droite - 1, bas - 1, theme.COPIE)

        # marge rouge de la feuille, entre la colonne d'auteur et le texte.
        # Elle commence sous l'en-tête : tracée depuis le haut, elle barrait
        # le mot TRANSCRIPTION.
        self.toile.filet(gauche + 16 + theme.GOUTTIERE - 6, zone_haut,
                         gauche + 16 + theme.GOUTTIERE - 6, zone_bas,
                         theme.MARGE_ROUGE)

        # --- en-tête
        self.toile.texte(gauche + 16, haut + 12, "TRANSCRIPTION",
                         self._polices.etiquette, theme.MACHINE)
        if self.partie:
            # la victime cède la place au titre quand la fenêtre est étroite
            place = droite - gauche - 200
            victime = self.toile.tronquer(
                f"{self.partie.affaire.victime.upper()} — VICTIME",
                self._polices.etiquette, place)
            if victime:
                self.toile.texte(droite - 16, haut + 12, victime,
                                 self._polices.etiquette, theme.MACHINE,
                                 ancre="ne")
        self.toile.filet(gauche + 16, haut + 30, droite - 16, haut + 30,
                         theme.FILET_DOUX)

        # --- champ de saisie
        self.toile.filet(gauche + 16, bas - HAUTEUR_CHAMP, droite - 16,
                         bas - HAUTEUR_CHAMP, theme.FILET_FORT)
        if self._generation is not None:
            self._dessiner_attente(gauche + 16, bas - 30,
                                   droite - 16 - 96 - 12)
        else:
            self.toile.texte(gauche + 16, bas - 30, ">", self._polices.corps,
                             theme.CARBONE)
            self._dessiner_champ(gauche + 34, bas - 30, droite - 16 - 96 - 12)

        # bouton envoyer
        bouton_gauche = droite - 16 - 96
        survole = self._survol_cle == "bouton:envoyer"
        self.toile.rect(bouton_gauche, bas - 38, droite - 16, bas - 10,
                        theme.ENCRE if survole else theme.PAPIER, theme.FILET_FORT)
        self.toile.texte(bouton_gauche + 48, bas - 24,
                         "…" if self.occupe else "ENVOYER", self._polices.bouton,
                         theme.SUR_ENCRE if survole else theme.ENCRE,
                         ancre="center")
        self._zones.append((bouton_gauche, bas - 38, droite - 16, bas - 10,
                            "bouton:envoyer"))

        # tampon de verdict, dans la bande réservée sous la transcription
        if tampon is not None:
            self.toile.canvas.create_image(
                droite - tampon.width() - 34, zone_bas + 6,
                image=tampon, anchor="nw")

    def _dessiner_attente(self, x: int, y: int, largeur: int) -> None:
        """Indicateur de génération, à la place du champ de saisie.

        La génération prend 21 à 39 s. Sans repère, la fenêtre paraissait
        figée. On affiche donc le temps écoulé et un point qui avance : pas de
        spinner, pas de barre de progression — on ne connaît pas l'avancement
        réel, et une fausse jauge serait un mensonge.
        """
        ecoule = int(time.monotonic() - self._generation)
        # L'horloge est le seul pictogramme du jeu. Elle marque le temps
        # écoulé, comme la vignette d'un procès-verbal — et c'est la seule
        # des six icônes livrées qui corresponde à quelque chose sur cet
        # écran. Les cinq autres ne désignent aucune action : les poser
        # serait de la décoration, pas de l'information.
        horloge = self.toile.image(theme.icone("horloge"))
        if horloge is not None:
            self.toile.canvas.create_image(x, y - 6, image=horloge, anchor="nw")
            x += horloge.width() + 10
        self.toile.texte(x, y, f"L'IA invente une affaire… {ecoule} s",
                         self._polices.corps, theme.MACHINE)
        # Un seul point, qui avance d'un cran par seconde. Trois points dont
        # certains s'allument laissaient une image vide une seconde sur
        # quatre (`ecoule % 4` sur trois points), et les points éteints ne
        # faisaient que 1,8:1 sur la copie : on ne voyait pas la piste.
        base = x + self.toile.largeur_texte(
            f"L'IA invente une affaire… {ecoule} s", self._polices.corps) + 14
        self.toile.rect(base + (ecoule % 3) * 8, y + 6,
                        base + (ecoule % 3) * 8 + 5, y + 11, theme.CARBONE)

    def _dessiner_champ(self, x: int, y: int, largeur: int) -> None:
        """Dessine le contenu de l'Entry, avec son curseur et sa sélection.

        L'Entry est hors écran : c'est le Canvas qui rend le texte. On lit
        `index(insert)` et `selection_present()` pour placer le curseur et
        peindre la sélection, comme le ferait le widget natif.
        """
        contenu = self._champ
        if not contenu:
            self.toile.texte(x, y, "Pose ta question…", self._polices.corps,
                             theme.MACHINE)
            if self._curseur_visible:
                self.toile.filet(x, y - 2, x, y + 16, theme.ENCRE, 2)
            return

        # sélection : un aplat carbone pâle sous le texte, comme un surligneur
        if self._saisie.selection_present():
            debut = int(self._saisie.index("sel.first"))
            fin = int(self._saisie.index("sel.last"))
            avant = self.toile.largeur_texte(contenu[:debut],
                                             self._polices.corps)
            apres = self.toile.largeur_texte(contenu[:fin],
                                             self._polices.corps)
            self.toile.rect(x + avant, y - 3, x + apres, y + 17,
                            theme.COPIE_CLAIR)

        # le texte est décalé pour que le curseur reste visible quand il
        # dépasse la largeur du champ
        position = int(self._saisie.index("insert"))
        largeur_avant = self.toile.largeur_texte(contenu[:position],
                                                 self._polices.corps)
        decalage = max(0, largeur_avant - largeur + 8)
        self.toile.texte(x - decalage, y, contenu, self._polices.corps,
                         theme.ENCRE)
        if self._curseur_visible:
            self.toile.filet(x + largeur_avant - decalage, y - 2,
                             x + largeur_avant - decalage, y + 16,
                             theme.ENCRE, 2)
        # Tkinter n'a pas de région de découpe : le texte est dessiné sans
        # limite, puis une bande opaque de la couleur de la feuille recouvre
        # ce qui dépasse. Sans elle, une question longue passait sous le
        # bouton ENVOYER. La bande s'arrête au bouton, qui est opaque et
        # dessiné juste après.
        self.toile.rect(x + largeur, y - 6, x + largeur + 12, y + 20,
                        theme.COPIE)

    def _image_tampon(self):
        """Tampon du verdict, composé sur le gris de la copie au build.

        Tkinter ne sait pas composer une image sur un item dessiné dessous :
        un PNG transparent laisserait voir le papier du Canvas à travers.
        """
        gagne = bool(self.partie and self.partie.verdict
                     and self.partie.verdict.gagne)
        nom = "affaire_classee_copie" if gagne else "verdict_rate_copie"
        return self.toile.image(theme.logo(nom))

    def _dessiner_transcription(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Rend les lignes de la transcription, avec défilement borné.

        On mesure d'abord la hauteur totale, on borne le défilement, puis on
        dessine. Sans cette borne, `_dire` mettait le défilement à l'infini et
        tout sortait de la zone. Le découpage est fait par l'appelant, qui
        recouvre les débordements.
        """
        largeur_texte = x2 - x1 - theme.GOUTTIERE
        hauteurs = [self.toile.hauteur_texte(texte, self._polices.corps,
                                             largeur_texte)
                    for _, texte, _ in self._lignes]
        total = sum(h + 18 for h in hauteurs)
        self._hauteur_contenu = total
        self._hauteur_zone = y2 - y1
        maximum = max(0, total - (y2 - y1))
        self._defilement = max(0, min(maximum, self._defilement))

        # Le défilement est calé sur un début de ligne : sans cela, la
        # première ligne visible était coupée en deux par la bande de
        # découpe et la feuille commençait au milieu d'une phrase.
        #
        # En bas de course, on remonte au contraire depuis la fin : la
        # dernière ligne doit être entière, pas coupée par le champ de saisie.
        hauteur_zone = y2 - y1
        if self._defilement >= maximum:
            debut = len(hauteurs)
            occupe = 0
            while debut > 0 and occupe + hauteurs[debut - 1] + 18 <= hauteur_zone:
                debut -= 1
                occupe += hauteurs[debut] + 18
        else:
            debut = 0
            reste = self._defilement
            while debut < len(hauteurs) and reste >= hauteurs[debut] + 18:
                reste -= hauteurs[debut] + 18
                debut += 1

        y = y1
        for (auteur, texte, tag), hauteur in zip(self._lignes[debut:],
                                                 hauteurs[debut:]):
            if y + hauteur > y2:
                break
            # l'auteur est tronqué plutôt que de déborder sur le texte
            etiquette = self.toile.tronquer(auteur.upper(),
                                            self._polices.etiquette,
                                            theme.GOUTTIERE - 20)
            self.toile.texte(x1, y, etiquette, self._polices.etiquette,
                             theme.MACHINE)
            self.toile.texte(x1 + theme.GOUTTIERE, y, texte,
                             self._polices.corps,
                             COULEURS_AUTEUR.get(tag, theme.ENCRE),
                             largeur=largeur_texte)
            y += hauteur + 18

        # barre de défilement, seulement si le contenu déborde
        if maximum > 0:
            hauteur_piste = y2 - y1
            curseur = max(24, int(hauteur_piste * (y2 - y1) / total))
            position = y1 + int(
                (hauteur_piste - curseur) * self._defilement / maximum)
            self.toile.rect(x2 - 3, y1, x2, y2, theme.FILET_DOUX)
            self.toile.rect(x2 - 3, position, x2, position + curseur,
                            theme.FILET_FORT)

    # ==================================================================
    # interactions
    # ==================================================================
    def _clic(self, evenement) -> None:
        for x1, y1, x2, y2, cle in reversed(self._zones):
            if x1 <= evenement.x <= x2 and y1 <= evenement.y <= y2:
                self._action(cle)
                return
        # clic dans le vide : le clavier revient au champ de saisie, sinon
        # taper une question ne faisait plus rien après un clic sur le fond
        self._saisie.focus_set()

    def _survol(self, evenement) -> None:
        cle = None
        for x1, y1, x2, y2, identifiant in reversed(self._zones):
            if x1 <= evenement.x <= x2 and y1 <= evenement.y <= y2:
                cle = identifiant
                break
        if cle != self._survol_cle:
            self._survol_cle = cle
            curseur = "hand2" if cle else "arrow"
            self.toile.canvas.configure(cursor=curseur)
            self._redessiner()

    def _molette(self, evenement) -> None:
        pas = -1 * (evenement.delta // 120) * 40
        maximum = max(0, self._hauteur_contenu - self._hauteur_zone)
        self._defilement = max(0, min(maximum, self._defilement + pas))
        self._redessiner()

    def _defiler(self, sens) -> str:
        """Défilement au clavier : une page, ou le début / la fin.

        `sens` vaut -1 (PageUp), 1 (PageDown), "debut" ou "fin". On renvoie
        "break" pour que l'Entry ne traite pas la touche : sans cela, PageUp
        déplacerait le curseur du texte au lieu de feuilleter.
        """
        maximum = max(0, self._hauteur_contenu - self._hauteur_zone)
        if sens == "debut":
            self._defilement = 0
        elif sens == "fin":
            self._defilement = maximum
        else:
            # une page moins une ligne, pour garder un repère de lecture
            self._defilement = max(0, min(maximum, self._defilement
                                          + sens * max(40, self._hauteur_zone - 40)))
        self._redessiner()
        return "break"

    def _saisie_changee(self, _=None) -> None:
        """Le contenu ou le curseur de l'Entry a changé : on redessine.

        On ne redessine que si quelque chose a bougé : `KeyRelease` se
        déclenche aussi sur Maj seul, et un redessin complet pour rien coûte
        cher. La position du curseur compte autant que le texte — une flèche
        gauche ne change pas le contenu mais déplace le trait.
        """
        etat = (self._saisie.get(), self._saisie.index("insert"))
        if etat != self._dernier_etat:
            self._dernier_etat = etat
            self._redessiner()

    def _echapper(self, _=None) -> str:
        """Échap vide la sélection de fiches, comme avant."""
        self.selection.clear()
        self._redessiner()
        return "break"

    @property
    def _champ(self) -> str:
        """Contenu du champ, lu depuis l'Entry."""
        return self._saisie.get()

    @_champ.setter
    def _champ(self, valeur: str) -> None:
        self._saisie.delete(0, "end")
        if valeur:
            self._saisie.insert(0, valeur)
        self._dernier_etat = (self._saisie.get(), self._saisie.index("insert"))

    def _action(self, cle: str) -> None:
        if cle == "bouton:envoyer":
            self.envoyer()
        elif cle == "bouton:confronter":
            self.confronter()
        elif cle == "bouton:accuser":
            self.accuser()
        elif cle == "bouton:nouvelle":
            self.nouvelle_partie()
        elif cle.startswith("fiche:"):
            self._basculer(cle.split(":", 1)[1])

    def _basculer(self, nom: str) -> None:
        if self.occupe or not self.partie or self.partie.finie:
            return
        if nom in self.selection:
            self.selection.remove(nom)
        else:
            self.selection.append(nom)
            if len(self.selection) > 2:
                self.selection.pop(0)
        self._redessiner()

    # ==================================================================
    # état
    # ==================================================================
    def _dire(self, auteur: str, texte: str, tag: str = "systeme") -> None:
        self._lignes.append((auteur, texte, tag))
        self._defilement = 10 ** 6          # borné au prochain dessin
        self._redessiner()

    def _occupe(self, actif: bool) -> None:
        self.occupe = actif
        self._redessiner()

    def _tic(self) -> None:
        # On redessine aussi pendant la génération : c'est ce qui fait
        # avancer le compteur de secondes et clignoter le curseur d'attente.
        if self._generation is not None or (self.partie and not self.partie.finie):
            self._redessiner()
        self._curseur_visible = not self._curseur_visible
        self.racine.after(1000, self._tic)

    def _pomper(self) -> None:
        try:
            while True:
                callback, reussi, charge = self.executeur.resultats.get_nowait()
                self._occupe(False)
                callback(reussi, charge)
        except queue.Empty:
            pass
        self.racine.after(100, self._pomper)

    def _selection(self, nombre: int) -> list[str] | None:
        if not self.partie:
            return None
        if len(self.selection) != nombre:
            self._dire("Système", f"Sélectionne exactement {nombre} suspect(s).")
            return None
        return list(self.selection)

    # ==================================================================
    # actions
    # ==================================================================
    def nouvelle_partie(self) -> None:
        if self.occupe:
            return
        self._lignes.clear()
        self.selection.clear()
        self._champ = ""
        self._defilement = 0
        self.partie = None
        self._generation = time.monotonic()
        self._graine_ambiance += 1
        self._occupe(True)
        self._dire("Système", "L'IA invente une affaire…")
        self.executeur.soumettre(self.fabrique, self._affaire_prete)

    def _affaire_prete(self, reussi: bool, charge) -> None:
        self._generation = None
        # La ligne d'attente a fait son temps : elle annonçait une génération
        # qui est finie, et restait au-dessus de l'affaire comme un brouillon
        # oublié. Le compteur du champ de saisie la remplaçait déjà pendant
        # l'attente ; ici, elle n'a plus rien à dire.
        self._lignes = [ligne for ligne in self._lignes
                        if not ligne[1].startswith("L'IA invente une affaire")]
        if not reussi:
            self._dire("Système", f"Génération impossible : {charge}")
            return
        self.partie = Partie(affaire=charge, fournisseur=self.fournisseur)
        a = charge
        self._dire("Affaire", f"{a.titre} — {a.lieu}, {a.heure}. "
                              f"Victime : {a.victime}.")
        self._dire("Résumé", a.resume, "scene")
        self._dire("Système", "Sélectionne un suspect et pose ta question. "
                              "Deux suspects + « Confronter » pour les mettre face à face.")
        self._redessiner()

    def envoyer(self) -> None:
        if self.occupe or not self.partie or self.partie.finie:
            return
        question = self._champ.strip()
        noms = self._selection(1)
        if not question or not noms:
            return
        self._champ = ""
        nom = noms[0]
        self._dire("Vous", question, "vous")
        self._occupe(True)
        self.executeur.soumettre(
            self.partie.interroger,
            lambda ok, charge: self._reponse_recue(nom, ok, charge),
            nom, question)

    def _reponse_recue(self, nom: str, reussi: bool, charge) -> None:
        if not reussi:
            self._dire("Système", f"Pas de réponse ({charge}). Question non décomptée.")
            return
        self._dire(nom, charge, "suspect")

    def confronter(self) -> None:
        if self.occupe or not self.partie or self.partie.finie:
            return
        noms = self._selection(2)
        if not noms:
            return
        self._dire("Confrontation", f"{noms[0]} face à {noms[1]}.", "scene")
        self._occupe(True)
        self.executeur.soumettre(self.partie.confronter, self._scene_recue, *noms)

    def _scene_recue(self, reussi: bool, charge) -> None:
        if not reussi:
            self._dire("Système", f"Confrontation impossible ({charge}). Non décomptée.")
            return
        self._dire("Scène", charge, "scene")

    def accuser(self) -> None:
        if self.occupe or not self.partie or self.partie.finie:
            return
        noms = self._selection(1)
        if not noms:
            return
        nom = noms[0]
        self._dire("Vous", f"J'accuse {nom}.", "vous")
        verdict = self.partie.accuser(nom)
        palmares.enregistrer(verdict, self.partie.affaire.titre)
        self._dire("Verdict",
                   ("Affaire résolue. " if verdict.gagne
                    else f"Raté : le coupable était {verdict.coupable}. ")
                   + f"Score final {verdict.score} en {verdict.secondes}s.", "verdict")
        self.selection.clear()
        # Le palmarès est relu à chaque dessin : `_dessiner_colonne` appelle
        # `palmares.lire()`. Le redessin ci-dessous suffit donc à l'afficher à
        # jour — mais c'est une intention, pas un effet de bord : c'est bien
        # pour cela qu'on redessine ici, et non parce que le verdict a changé
        # d'état.
        self._redessiner()
