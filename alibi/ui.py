"""Vue Tkinter. Aucune règle de jeu ici : tout passe par Partie.

Direction « le procès-verbal » : papier, copie carbone, fiches cartonnées,
tampon rouge. Les jetons de design sont dans theme.py.
"""
from __future__ import annotations

import queue
import tkinter as tk
from tkinter import font as tkfont
from typing import Callable

from . import palmares, theme
from .executeur import Executeur
from .fournisseurs import Fournisseur
from .modele import Affaire
from .moteur import Partie

COULEURS_AUTEUR = {"vous": theme.CARBONE, "suspect": theme.ENCRE,
                   "scene": theme.MACHINE, "systeme": theme.MACHINE,
                   "verdict": theme.TAMPON}


class Fiche(tk.Frame):
    """Une fiche suspect : photo, numéro, nom, rôle, compteur de questions."""

    def __init__(self, parent, numero: int, suspect, polices, commande):
        super().__init__(parent, bg=theme.COPIE, highlightthickness=1,
                         highlightbackground=theme.FILET_FORT, bd=0)
        self.suspect = suspect
        self.numero = numero
        self._commande = commande
        self._selectionnee = False
        self._questions = 0
        self._polices = polices

        self.canvas = tk.Canvas(self, width=140, height=76, bg=theme.COPIE,
                                highlightthickness=0, bd=0)
        self.canvas.pack(fill="x")
        self._dessiner_portrait()

        self.etiquette_num = tk.Label(self, text=f"{numero:02d}", bg=theme.PAPIER,
                                      fg=theme.ENCRE, font=polices.petit, padx=3)
        self.etiquette_num.place(x=5, y=5)

        self.nom = tk.Label(self, text=suspect.nom, bg=theme.COPIE, fg=theme.ENCRE,
                            font=polices.nom, anchor="w", padx=7, pady=0)
        self.nom.pack(fill="x", pady=(4, 0))
        self.role = tk.Label(self, text=suspect.role, bg=theme.COPIE, fg=theme.MACHINE,
                             font=polices.role, anchor="w", padx=7)
        self.role.pack(fill="x")

        self.compteur = tk.Canvas(self, height=12, bg=theme.COPIE,
                                  highlightthickness=0, bd=0)
        self.compteur.pack(fill="x", padx=7, pady=(3, 5))
        self._dessiner_compteur()

        for widget in (self, self.canvas, self.nom, self.role, self.compteur):
            widget.bind("<Button-1>", self._clic)
            widget.configure(cursor="hand2")

    def _dessiner_portrait(self) -> None:
        self.canvas.delete("all")
        largeur, hauteur = 140, 76
        chemin = theme.portrait(self.suspect.nom)
        if chemin is not None:
            try:
                self._image = tk.PhotoImage(file=str(chemin))
                self.canvas.create_image(largeur // 2, hauteur // 2, image=self._image)
                return
            except tk.TclError:
                pass
        # placeholder hachuré : le jeu tourne sans assets
        self.canvas.create_rectangle(0, 0, largeur, hauteur, fill="#CFCABA", outline="")
        for x in range(0, largeur, 7):
            self.canvas.create_line(x, 0, x, hauteur, fill="#B4AF9F")
        self.canvas.create_oval(52, 8, 88, 44, fill="#A9A493", outline="")
        self.canvas.create_arc(34, 40, 106, 112, start=0, extent=180,
                               fill="#A9A493", outline="")

    def _dessiner_compteur(self) -> None:
        self.compteur.delete("all")
        for i in range(5):
            couleur = theme.CARBONE if i < self._questions else theme.FILET
            self.compteur.create_rectangle(i * 5, 1, i * 5 + 3, 9,
                                           fill=couleur, outline="")

    def _clic(self, _=None) -> None:
        self._commande(self)

    def basculer(self) -> None:
        self._selectionnee = not self._selectionnee
        self._appliquer_etat()

    def selectionner(self, actif: bool) -> None:
        self._selectionnee = actif
        self._appliquer_etat()

    def _appliquer_etat(self) -> None:
        if self._selectionnee:
            self.configure(highlightbackground=theme.TAMPON, highlightthickness=2)
            self.canvas.create_oval(66, -4, 74, 4, fill=theme.TAMPON, outline="",
                                    tags="point")
        else:
            self.configure(highlightbackground=theme.FILET_FORT, highlightthickness=1)
            self.canvas.delete("point")

    def noter_question(self) -> None:
        self._questions = min(5, self._questions + 1)
        self._dessiner_compteur()


class Application:
    def __init__(self, racine: tk.Tk, fournisseur: Fournisseur,
                 fabrique: Callable[[], Affaire]):
        self.racine = racine
        self.fournisseur = fournisseur
        self.fabrique = fabrique
        self.executeur = Executeur()
        self.partie: Partie | None = None
        self.occupe = False
        self.fiches: list[Fiche] = []
        self._polices = theme.polices(racine)
        self._construire()
        self.racine.after(100, self._pomper)
        self.racine.after(1000, self._tic)
        self.nouvelle_partie()

    # ---------- construction ----------
    def _construire(self) -> None:
        self.racine.title("ALIBI — le coupable est dans la pièce")
        self.racine.geometry(theme.geometrie(self.racine))
        self.racine.minsize(theme.LARGEUR_MIN, theme.HAUTEUR_MIN)
        self.racine.configure(bg=theme.PAPIER)

        self._construire_bandeau()

        corps = tk.Frame(self.racine, bg=theme.PAPIER)
        corps.pack(fill="both", expand=True)
        self._construire_colonne(corps)
        self._construire_dossier(corps)

    def _construire_bandeau(self) -> None:
        bandeau = tk.Frame(self.racine, bg=theme.PAPIER)
        bandeau.pack(fill="x", padx=theme.MARGE, pady=(14, 0))
        # grid : le titre absorbe la place restante, les stats gardent leur taille
        bandeau.columnconfigure(1, weight=1)

        gauche = tk.Frame(bandeau, bg=theme.PAPIER)
        gauche.grid(row=0, column=0, sticky="sw")
        tk.Label(gauche, text="PROCÈS-VERBAL", bg=theme.PAPIER, fg=theme.MACHINE,
                 font=self._polices.etiquette, anchor="w").pack(anchor="w")
        self.numero_pv = tk.Label(gauche, text="N° 0000", bg=theme.PAPIER,
                                  fg=theme.ENCRE, font=self._polices.chiffre, anchor="w")
        self.numero_pv.pack(anchor="w")

        self.titre_affaire = tk.Label(bandeau, text="", bg=theme.PAPIER, fg=theme.ENCRE,
                                      font=self._polices.titre, anchor="w",
                                      justify="left")
        self.titre_affaire.grid(row=0, column=1, sticky="sw", padx=(24, 16))

        self.stats = tk.Frame(bandeau, bg=theme.PAPIER)
        self.stats.grid(row=0, column=2, sticky="se")
        self._valeurs: dict[str, tk.Label] = {}
        for index, (cle, libelle) in enumerate(
                (("potentiel", "POTENTIEL"), ("questions", "QUESTIONS"),
                 ("confrontations", "CONFRONT."), ("temps", "TEMPS"))):
            bloc = tk.Frame(self.stats, bg=theme.PAPIER)
            bloc.grid(row=0, column=index, padx=(18, 0), sticky="se")
            tk.Label(bloc, text=libelle, bg=theme.PAPIER, fg=theme.MACHINE,
                     font=self._polices.etiquette).pack(anchor="e")
            valeur = tk.Label(bloc, text="—", bg=theme.PAPIER,
                              fg=theme.CARBONE if cle == "potentiel" else theme.ENCRE,
                              font=self._polices.chiffre)
            valeur.pack(anchor="e")
            self._valeurs[cle] = valeur

        tk.Frame(self.racine, bg=theme.FILET_FORT, height=1).pack(
            fill="x", padx=theme.MARGE, pady=(10, 0))

    def _construire_colonne(self, parent) -> None:
        colonne = tk.Frame(parent, bg=theme.PAPIER, width=theme.COLONNE_GAUCHE)
        colonne.pack(side="left", fill="y", padx=(theme.MARGE, 0), pady=14)
        colonne.pack_propagate(False)

        entete = tk.Frame(colonne, bg=theme.PAPIER)
        entete.pack(fill="x")
        tk.Label(entete, text="FICHES", bg=theme.PAPIER, fg=theme.MACHINE,
                 font=self._polices.etiquette).pack(side="left")
        self.compte_suspects = tk.Label(entete, text="", bg=theme.PAPIER,
                                        fg=theme.ENCRE, font=self._polices.petit)
        self.compte_suspects.pack(side="right")
        tk.Frame(colonne, bg=theme.FILET, height=1).pack(fill="x", pady=(5, 10))

        # Ordre de pack = ordre d'allocation. Les blocs ancrés en bas sont
        # packés AVANT la grille : ils gardent leur hauteur naturelle, et la
        # grille absorbe ce qui reste. Dans l'autre sens, Tk écrasait les
        # boutons quand la fenêtre était courte.
        self.palmares = tk.Label(colonne, text="", bg=theme.PAPIER, fg=theme.MACHINE,
                                 font=self._polices.petit, anchor="sw", justify="left",
                                 wraplength=theme.COLONNE_GAUCHE - 10)
        self.palmares.pack(side="bottom", fill="x", pady=(10, 0))

        self.aide = tk.Label(colonne, text="", bg=theme.PAPIER, fg=theme.MACHINE,
                             font=self._polices.petit, anchor="w", justify="left",
                             wraplength=theme.COLONNE_GAUCHE - 10)
        self.aide.pack(side="bottom", fill="x", pady=(8, 0))

        self.actions = tk.Frame(colonne, bg=theme.PAPIER)
        self.actions.pack(side="bottom", fill="x", pady=(10, 0))
        self.bouton_confronter = self._bouton(self.actions, "Confronter", self.confronter)
        self.bouton_accuser = self._bouton(self.actions, "Accuser", self.accuser,
                                           principal=True)
        self.bouton_nouvelle = self._bouton(self.actions, "Nouvelle affaire",
                                            self.nouvelle_partie)

        # La grille défile : sur une fenêtre courte, les fiches 03 et 04
        # restent atteignables au lieu d'être rognées.
        self._toile = tk.Canvas(colonne, bg=theme.PAPIER, highlightthickness=0,
                                bd=0, width=1, height=1)
        self._toile.pack(fill="both", expand=True)
        self.grille = tk.Frame(self._toile, bg=theme.PAPIER)
        self._fenetre_grille = self._toile.create_window(
            (0, 0), window=self.grille, anchor="nw")
        self._toile.bind("<Configure>", self._ajuster_grille)
        self.grille.bind("<Configure>", self._ajuster_defilement)
        self._toile.bind("<MouseWheel>", self._defiler_grille)

    def _ajuster_grille(self, evenement) -> None:
        self._toile.itemconfigure(self._fenetre_grille, width=evenement.width)

    def _ajuster_defilement(self, _=None) -> None:
        self._toile.configure(scrollregion=self._toile.bbox("all"))

    def _defiler_grille(self, evenement) -> None:
        self._toile.yview_scroll(-1 * (evenement.delta // 120), "units")

    def _bouton(self, parent, texte: str, action, principal: bool = False) -> tk.Button:
        bouton = tk.Button(parent, text=texte.upper(), command=action,
                           font=self._polices.bouton, bg=theme.PAPIER, fg=theme.ENCRE,
                           activebackground=theme.ENCRE, activeforeground=theme.PAPIER,
                           relief="flat", bd=0, highlightthickness=3 if principal else 1,
                           highlightbackground=theme.ENCRE if principal else theme.FILET_FORT,
                           highlightcolor=theme.ENCRE, padx=8, pady=5, cursor="hand2")
        bouton.pack(fill="x", pady=2)
        return bouton

    def _construire_dossier(self, parent) -> None:
        dossier = tk.Frame(parent, bg=theme.COPIE)
        dossier.pack(side="left", fill="both", expand=True,
                     padx=(14, theme.MARGE), pady=14)

        entete = tk.Frame(dossier, bg=theme.COPIE)
        entete.pack(fill="x", padx=16, pady=(12, 0))
        tk.Label(entete, text="TRANSCRIPTION", bg=theme.COPIE, fg=theme.MACHINE,
                 font=self._polices.etiquette).pack(side="left")
        self.entete_victime = tk.Label(entete, text="", bg=theme.COPIE,
                                       fg=theme.MACHINE, font=self._polices.etiquette)
        self.entete_victime.pack(side="right")
        tk.Frame(dossier, bg=theme.FILET, height=1).pack(fill="x", padx=16, pady=(5, 0))

        cadre = tk.Frame(dossier, bg=theme.COPIE)
        cadre.pack(fill="both", expand=True, padx=16, pady=(10, 0))
        # width/height explicites : sinon le Text impose 80x24 caractères et
        # déborde de la fenêtre au lieu de suivre la place disponible.
        self.zone = tk.Text(cadre, wrap="word", state="disabled", bg=theme.COPIE,
                            fg=theme.ENCRE, font=self._polices.corps, relief="flat",
                            bd=0, highlightthickness=0, padx=0, pady=0,
                            spacing1=2, spacing3=8, cursor="arrow",
                            width=1, height=1)
        barre = tk.Scrollbar(cadre, command=self.zone.yview, width=10)
        self.zone.configure(yscrollcommand=barre.set)
        barre.pack(side="right", fill="y")
        self.zone.pack(side="left", fill="both", expand=True)

        # Gouttière : l'auteur occupe une colonne fixe à gauche, le texte est
        # aligné sur la même marge. `lmargin1` seul suffit — pas de justify.
        self.zone.tag_configure("auteur", font=self._polices.etiquette,
                                foreground=theme.MACHINE,
                                lmargin1=0, lmargin2=0, spacing1=6)
        for tag, couleur in COULEURS_AUTEUR.items():
            self.zone.tag_configure(tag, foreground=couleur)
        self.zone.tag_configure("scene", foreground=theme.MACHINE, font=(
            self._polices.corps[0], self._polices.corps[1], "italic"))
        self.zone.tag_configure("verdict", foreground=theme.TAMPON,
                                font=(self._polices.corps[0], self._polices.corps[1], "bold"))
        self.zone.tag_configure("gouttiere", lmargin1=theme.GOUTTIERE,
                                lmargin2=theme.GOUTTIERE, spacing3=10)

        tk.Frame(dossier, bg=theme.FILET_FORT, height=1).pack(fill="x", padx=16, pady=(10, 0))
        bas = tk.Frame(dossier, bg=theme.COPIE)
        bas.pack(fill="x", padx=16, pady=(8, 12))
        tk.Label(bas, text=">", bg=theme.COPIE, fg=theme.CARBONE,
                 font=self._polices.corps).pack(side="left", padx=(0, 8))
        self.champ = tk.Entry(bas, font=self._polices.corps, bg=theme.COPIE,
                              fg=theme.ENCRE, relief="flat", bd=0, width=1,
                              highlightthickness=0, insertbackground=theme.ENCRE)
        self.champ.pack(side="left", fill="x", expand=True, ipady=4)
        self.champ.bind("<Return>", lambda _: self.envoyer())
        self.bouton_envoyer = tk.Button(
            bas, text="ENVOYER", command=self.envoyer, font=self._polices.bouton,
            bg=theme.PAPIER, fg=theme.ENCRE, activebackground=theme.ENCRE,
            activeforeground=theme.PAPIER, relief="flat", bd=0, highlightthickness=1,
            highlightbackground=theme.FILET_FORT, padx=16, pady=6, cursor="hand2")
        self.bouton_envoyer.pack(side="left", padx=(10, 0))
        tk.Frame(bas, bg=theme.ENCRE, height=1).pack(side="bottom", fill="x")

    # ---------- affichage ----------
    def _dire(self, auteur: str, texte: str, tag: str = "systeme") -> None:
        self.zone.configure(state="normal")
        self.zone.insert("end", f"{auteur.upper()}\n", ("auteur",))
        self.zone.insert("end", f"{texte}\n\n", (tag, "gouttiere"))
        self.zone.configure(state="disabled")
        self.zone.see("end")

    def _occupe(self, actif: bool) -> None:
        self.occupe = actif
        etat = "disabled" if actif else "normal"
        self.champ.configure(state=etat)
        self.bouton_envoyer.configure(state=etat,
                                      text="…" if actif else "ENVOYER")
        for bouton in (self.bouton_confronter, self.bouton_accuser,
                       self.bouton_nouvelle):
            bouton.configure(state=etat)
        if not actif:
            self.champ.focus_set()

    def _maj_info(self) -> None:
        if not self.partie:
            return
        p = self.partie
        self._valeurs["potentiel"].config(text=str(p.potentiel))
        self._valeurs["questions"].config(text=f"{p.questions:02d}")
        self._valeurs["confrontations"].config(text=f"{p.confrontations:02d}")
        self._valeurs["temps"].config(text=f"{p.secondes // 60:02d}:{p.secondes % 60:02d}")

    def _tic(self) -> None:
        self._maj_info()
        self.racine.after(1000, self._tic)

    def _afficher_palmares(self) -> None:
        entrees = palmares.lire()[:3]
        lignes = ["MEILLEURS SCORES"]
        if entrees:
            lignes += [f"{e['score']:>4}  {e['secondes']:>3}s  "
                       f"{'✓' if e['gagne'] else '✗'}  {e['titre'][:14]}"
                       for e in entrees]
        else:
            lignes.append("(aucune partie)")
        self.palmares.config(text="\n".join(lignes))

    # ---------- plomberie ----------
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
        choisies = [f for f in self.fiches if f._selectionnee]
        if len(choisies) != nombre:
            self._dire("Système", f"Sélectionne exactement {nombre} suspect(s).")
            return None
        return [f.suspect.nom for f in choisies]

    def _clic_fiche(self, fiche: Fiche) -> None:
        if self.occupe or not self.partie or self.partie.finie:
            return
        fiche.basculer()
        choisies = [f for f in self.fiches if f._selectionnee]
        if len(choisies) > 2:
            choisies[0].selectionner(False)
        self._maj_aide()

    def _maj_aide(self) -> None:
        choisies = [f for f in self.fiches if f._selectionnee]
        if len(choisies) == 1:
            self.aide.config(text=f"{choisies[0].suspect.nom} sélectionné. "
                                  f"Pose une question, ou choisis-en un second "
                                  f"pour confronter.")
        elif len(choisies) == 2:
            self.aide.config(text=f"{choisies[0].suspect.nom} face à "
                                  f"{choisies[1].suspect.nom}. « Confronter » "
                                  f"coûte 100 points.")
        else:
            self.aide.config(text="Sélectionne une fiche pour l'interroger, "
                                  "deux pour les confronter.")

    # ---------- actions ----------
    def nouvelle_partie(self) -> None:
        if self.occupe:
            return
        self.zone.configure(state="normal")
        self.zone.delete("1.0", "end")
        self.zone.configure(state="disabled")
        for fiche in self.fiches:
            fiche.destroy()
        self.fiches = []
        self.partie = None
        self.titre_affaire.config(text="")
        self.entete_victime.config(text="")
        self.compte_suspects.config(text="")
        self._occupe(True)
        self._dire("Système", "L'IA invente une affaire…")
        self.executeur.soumettre(self.fabrique, self._affaire_prete)

    def _affaire_prete(self, reussi: bool, charge) -> None:
        if not reussi:
            self._dire("Système", f"Génération impossible : {charge}")
            return
        self.partie = Partie(affaire=charge, fournisseur=self.fournisseur)
        a = charge
        self.titre_affaire.config(text=a.titre)
        self.entete_victime.config(text=f"{a.victime.upper()} — VICTIME")
        self.compte_suspects.config(text=f"{len(a.suspects)} SUSPECTS")
        # numéro stable pour une même affaire (hash() change à chaque processus)
        empreinte = sum(ord(c) * (i + 1) for i, c in enumerate(a.titre))
        self.numero_pv.config(text=f"N° {empreinte % 9000 + 1000:04d}")

        for index, suspect in enumerate(a.suspects, start=1):
            fiche = Fiche(self.grille, index, suspect, self._polices, self._clic_fiche)
            fiche.grid(row=(index - 1) // 2, column=(index - 1) % 2,
                       padx=(0, 8) if index % 2 else (0, 0), pady=(0, 8), sticky="nsew")
            self.fiches.append(fiche)
        self.grille.columnconfigure(0, weight=1)
        self.grille.columnconfigure(1, weight=1)

        self._dire("Affaire", f"{a.titre} — {a.lieu}, {a.heure}. "
                              f"Victime : {a.victime}.")
        self._dire("Résumé", a.resume, "scene")
        self._dire("Système", "Sélectionne un suspect et pose ta question. "
                              "Deux suspects + « Confronter » pour les mettre face à face.")
        self._maj_info()
        self._maj_aide()
        self._afficher_palmares()

    def envoyer(self) -> None:
        if self.occupe or not self.partie or self.partie.finie:
            return
        question = self.champ.get().strip()
        noms = self._selection(1)
        if not question or not noms:
            return
        self.champ.delete(0, "end")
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
        for fiche in self.fiches:
            if fiche.suspect.nom == nom:
                fiche.noter_question()
        self._maj_info()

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
        self._maj_info()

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
        for fiche in self.fiches:
            fiche.selectionner(False)
        self._afficher_palmares()
        self._maj_info()
        self._maj_aide()
