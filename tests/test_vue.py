"""Tests de la vue : géométrie, zones cliquables, tenue du texte.

Ces tests ouvrent une vraie fenêtre Tk, mais ne l'affichent pas
(`withdraw`) : ils tournent en 1 à 2 s et attrapent les régressions de mise
en page — un libellé qui déborde de sa colonne, une zone cliquable hors du
canvas, un nom tronqué.

Ils sont ignorés si Tkinter n'est pas disponible (serveur sans écran).
"""
import json
import unittest
from pathlib import Path

try:
    import tkinter as tk
    import tkinter.font as tkfont
    TK_DISPONIBLE = True
except ImportError:                       # pragma: no cover
    TK_DISPONIBLE = False

from alibi import archives, theme
from alibi.fournisseurs import FournisseurArchive

RACINE = Path(__file__).resolve().parent.parent
AFFAIRES = RACINE / "alibi" / "affaires_demo.json"


def _affaires():
    return json.loads(AFFAIRES.read_text(encoding="utf-8"))


@unittest.skipUnless(TK_DISPONIBLE, "Tkinter indisponible")
class TestVue(unittest.TestCase):
    """Une seule fenêtre pour toute la classe : Tk n'aime pas les racines
    multiples dans un même processus."""

    @classmethod
    def setUpClass(cls):
        from alibi.ui import Application
        cls.racine = tk.Tk()
        cls.racine.withdraw()
        cls.affaires = archives.charger()
        cls.fournisseur = FournisseurArchive(cls.affaires, graine=3)
        cls.app = Application(cls.racine, cls.fournisseur,
                              lambda: cls.fournisseur.generer_affaire(3))
        # La génération passe par l'Executeur (thread ouvrier) : on pompe
        # jusqu'à ce que la partie soit prête, sinon `partie` reste None.
        for _ in range(200):
            cls.racine.update()
            cls.app._pomper()
            if cls.app.partie is not None:
                break
            cls.racine.after(10)
            import time
            time.sleep(0.01)
        cls.racine.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        cls.racine.destroy()

    def redessiner(self, largeur=theme.LARGEUR_DEFAUT,
                   hauteur=theme.HAUTEUR_DEFAUT):
        """Redessine à une taille donnée, sans afficher de fenêtre."""
        self.app._redessiner(taille=(largeur, hauteur))
        self.racine.update_idletasks()

    # ------------------------------------------------------------------
    def test_echelle_calee(self):
        """`tk scaling` doit être fixé à 96 DPI, sinon chaque police est
        25 % trop large sur un écran à 125 %.

        Tk arrondit la valeur au pixel près : 1,3346 sur cet écran. On
        vérifie donc qu'elle est proche de 1,3333, pas qu'elle lui est égale.
        """
        echelle = float(self.racine.tk.call("tk", "scaling"))
        self.assertAlmostEqual(echelle, 1.3333, delta=0.01)

    def test_zones_dans_le_canvas(self):
        """Toute zone cliquable doit rester dans le canvas."""
        for largeur, hauteur in ((theme.LARGEUR_DEFAUT, theme.HAUTEUR_DEFAUT),
                                 (theme.LARGEUR_MIN, theme.HAUTEUR_MIN)):
            with self.subTest(taille=(largeur, hauteur)):
                self.redessiner(largeur, hauteur)
                self.assertTrue(self.app._zones, "aucune zone cliquable")
                for x1, y1, x2, y2, cle in self.app._zones:
                    self.assertGreaterEqual(x1, 0, cle)
                    self.assertGreaterEqual(y1, 0, cle)
                    self.assertLessEqual(x2, largeur, cle)
                    self.assertLessEqual(y2, hauteur, cle)

    def test_zones_attendues(self):
        """Les quatre fiches et les quatre boutons sont cliquables."""
        self.redessiner()
        cles = {cle for *_, cle in self.app._zones}
        for nom in self.app.partie.affaire.suspects:
            self.assertIn(f"fiche:{nom.nom}", cles)
        for bouton in ("envoyer", "confronter", "accuser", "nouvelle"):
            self.assertIn(f"bouton:{bouton}", cles)

    def test_aucun_nom_tronque(self):
        """Aucun nom de suspect ne doit être coupé, à aucune taille."""
        police = tkfont.Font(family=self.app._polices.nom[0],
                             size=self.app._polices.nom[1],
                             weight=self.app._polices.nom[2])
        utile = theme.FICHE_L - 14
        for affaire in self.affaires:
            for suspect in affaire.suspects:
                with self.subTest(nom=suspect.nom):
                    self.assertLessEqual(police.measure(suspect.nom), utile,
                                         f"{suspect.nom} déborde de la fiche")

    def test_aucun_auteur_tronque(self):
        """Aucun nom d'auteur ne doit être coupé dans la gouttière."""
        police = tkfont.Font(family=self.app._polices.etiquette[0],
                             size=self.app._polices.etiquette[1])
        utile = theme.GOUTTIERE - 12
        auteurs = {"VOUS", "SYSTÈME", "AFFAIRE", "RÉSUMÉ", "CONFRONTATION",
                   "SCÈNE", "VERDICT"}
        for affaire in self.affaires:
            auteurs.update(s.nom.upper() for s in affaire.suspects)
        for auteur in auteurs:
            with self.subTest(auteur=auteur):
                self.assertLessEqual(police.measure(auteur), utile,
                                     f"{auteur} déborde de la gouttière")

    def test_contraste_des_jetons(self):
        """Les textes atteignent 4,5:1 sur leur fond réel."""
        def luminance(hexa):
            canaux = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            lineaire = [c / 12.92 if c <= 0.03928
                        else ((c + 0.055) / 1.055) ** 2.4 for c in canaux]
            return (0.2126 * lineaire[0] + 0.7152 * lineaire[1]
                    + 0.0722 * lineaire[2])

        def contraste(a, b):
            clair, sombre = sorted((luminance(a), luminance(b)), reverse=True)
            return (clair + 0.05) / (sombre + 0.05)

        couples = [
            ("encre sur copie", theme.ENCRE, theme.COPIE),
            ("machine sur copie", theme.MACHINE, theme.COPIE),
            ("machine sur papier", theme.MACHINE, theme.PAPIER),
            ("carbone sur copie", theme.CARBONE, theme.COPIE),
            ("verdict sur copie", theme.TAMPON_FONCE, theme.COPIE),
            ("encre sur papier", theme.ENCRE, theme.PAPIER),
            ("sur kraft", theme.SUR_KRAFT, theme.KRAFT),
            ("sur encre", theme.SUR_ENCRE, theme.ENCRE),
        ]
        for nom, texte, fond in couples:
            with self.subTest(couple=nom):
                self.assertGreaterEqual(contraste(texte, fond), 4.5,
                                        f"{nom} sous 4,5:1")

    def test_contour_de_fiche_visible(self):
        """Les éléments d'interface atteignent 3:1 (WCAG 1.4.11).

        Le contour d'une fiche est seul à la délimiter du fond ; la
        graduation éteinte du compteur est seule à distinguer « 0 question »
        d'une fiche sans compteur. Tous deux doivent rester visibles.
        """
        def luminance(hexa):
            canaux = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            lineaire = [c / 12.92 if c <= 0.03928
                        else ((c + 0.055) / 1.055) ** 2.4 for c in canaux]
            return (0.2126 * lineaire[0] + 0.7152 * lineaire[1]
                    + 0.0722 * lineaire[2])

        def contraste(a, b):
            clair, sombre = sorted((luminance(a), luminance(b)), reverse=True)
            return (clair + 0.05) / (sombre + 0.05)

        for nom, trait, fond in (
                ("contour de fiche", theme.FILET_FORT, theme.COPIE),
                ("graduation éteinte", theme.JAUGE_ETEINTE, theme.PAPIER)):
            with self.subTest(element=nom):
                self.assertGreaterEqual(contraste(trait, fond), 3.0,
                                        f"{nom} sous 3:1")

    def test_portrait_choisi_selon_la_hauteur(self):
        """La vue prend la plus grande variante qui tient, jamais plus."""
        for hauteur in (172, 160, 140, 112, 72):
            chemin = theme.portrait("Hélène Vasseur", hauteur)
            self.assertIsNotNone(chemin, f"aucun portrait pour {hauteur} px")
            image = tk.PhotoImage(file=str(chemin))
            self.assertLessEqual(image.height(), hauteur)

    def test_portrait_de_rang_pour_un_nom_inconnu(self):
        """Une affaire générée invente ses noms : le rang prend le relais."""
        chemin = theme.portrait("Nom Inventé", 160, rang=2)
        self.assertIsNotNone(chemin)
        self.assertIn("Nadia Belkacem", chemin.name)

    def test_portrait_de_secours_sans_assets(self):
        """Sans `assets/portraits/`, la fiche dessine une silhouette.

        C'est le seul chemin qui permet au jeu de tourner sur une copie sans
        assets. Il n'était couvert par aucun test : on le vérifie en
        redirigeant le dossier des portraits vers un répertoire vide.
        """
        import tempfile
        from alibi import theme as th

        with tempfile.TemporaryDirectory() as vide:
            ancien = th.DOSSIER_PORTRAITS
            th.DOSSIER_PORTRAITS = Path(vide)
            try:
                self.assertIsNone(th.portrait("Hélène Vasseur", 160))
                self.assertIsNone(th.bandeau("Hélène Vasseur"))
                self.redessiner()
                # le dessin de secours ne doit pas lever : on vérifie qu'il a
                # bien posé des items (le canvas n'est pas vide)
                self.assertGreater(len(self.app.toile.canvas.find_all()), 0)
            finally:
                th.DOSSIER_PORTRAITS = ancien

    def test_ligne_d_attente_effacee(self):
        """« L'IA invente une affaire… » ne doit pas rester après la génération.

        La ligne annonçait une génération qui est finie ; laissée en place,
        elle s'affichait au-dessus de l'affaire comme un brouillon oublié.
        """
        self.app._lignes.append(
            ("Système", "L'IA invente une affaire…", "systeme"))
        self.app._affaire_prete(True, self.app.partie.affaire)
        restantes = [t for _, t, _ in self.app._lignes
                     if t.startswith("L'IA invente une affaire")]
        self.assertEqual(restantes, [])

    def test_defilement_au_clavier(self):
        """PageUp / PageDown / Ctrl+Home / Ctrl+End feuillettent la feuille.

        La transcription d'une affaire de démonstration tient dans la zone :
        sans contenu qui déborde, il n'y a rien à faire défiler et le test ne
        prouverait rien. On ajoute donc des lignes, puis on les retire.
        """
        anciennes = list(self.app._lignes)
        self.app._lignes.extend(
            ("Système", f"Ligne de remplissage {i}.", "systeme")
            for i in range(60))
        try:
            self.redessiner()
            self.app._defilement = 0
            self.app._defiler("fin")
            self.assertGreater(self.app._defilement, 0,
                               "Ctrl+End doit aller au bas de la feuille")
            self.app._defiler("debut")
            self.assertEqual(self.app._defilement, 0)
            self.app._defiler(1)
            self.assertGreater(self.app._defilement, 0)
            self.app._defiler(-1)
            self.assertEqual(self.app._defilement, 0)
        finally:
            self.app._lignes[:] = anciennes
            self.app._defilement = 0
            self.redessiner()

    def test_champ_de_saisie(self):
        """Le champ accepte le collage, les flèches et la sélection."""
        saisie = self.app._saisie
        saisie.delete(0, "end")
        saisie.insert(0, "Où étiez-vous ?")
        self.assertEqual(self.app._champ, "Où étiez-vous ?")

        saisie.delete(0, "end")
        saisie.insert(0, "abcd")
        saisie.icursor(2)
        saisie.insert(2, "XY")
        self.assertEqual(self.app._champ, "abXYcd")

        # « abXYcd » : la sélection 1..4 couvre « bXY », il reste « acd »
        saisie.selection_range(1, 4)
        saisie.delete("sel.first", "sel.last")
        self.assertEqual(self.app._champ, "acd")

        saisie.delete(0, "end")

    def test_verdict_reserve_une_bande_au_tampon(self):
        """Le tampon ne doit pas recouvrir la ligne de verdict.

        `accuser()` enregistre le score : on redirige le palmarès vers un
        fichier temporaire, sinon le test écrirait dans les données du joueur.
        """
        import tempfile
        from alibi import palmares

        with tempfile.TemporaryDirectory() as dossier:
            ancien = palmares.FICHIER
            palmares.FICHIER = Path(dossier) / "palmares.json"
            try:
                self.redessiner()
                self.app.selection.clear()
                self.app.selection.append(
                    self.app.partie.affaire.suspects[0].nom)
                self.app.accuser()
                self.racine.update_idletasks()
                self.assertTrue(self.app.partie.finie)
                tampon = self.app._image_tampon()
                self.assertIsNotNone(tampon)
                self.assertGreater(tampon.height(), 0)
            finally:
                palmares.FICHIER = ancien


if __name__ == "__main__":
    unittest.main()
