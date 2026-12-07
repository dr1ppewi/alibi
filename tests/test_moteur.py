"""Tests du moteur : aucun réseau, aucune fenêtre, moins d'une seconde."""
import unittest

from alibi import score
from alibi.modele import Affaire, AffaireInvalide
from alibi.moteur import CoupImpossible, Partie


def donnees_affaire(coupable="Alice", noms=("Alice", "Bob", "Chloé", "Dan")):
    return {"titre": "T", "lieu": "L", "victime": "V", "heure": "H", "resume": "R",
            "coupable": coupable,
            "suspects": [{"nom": n, "role": "r", "personnalite": "p", "alibi": "a",
                          "secret": "s", "sait": "i"} for n in noms]}


class FauxFournisseur:
    nom = "faux"

    def __init__(self, echouer=False):
        self.echouer = echouer
        self.appels = 0

    def generer_affaire(self, graine):
        return Affaire.depuis_dict(donnees_affaire())

    def repondre(self, affaire, suspect, historique, question):
        self.appels += 1
        if self.echouer:
            raise RuntimeError("panne")
        return f"{suspect.nom} répond."

    def confronter(self, affaire, a, b):
        self.appels += 1
        if self.echouer:
            raise RuntimeError("panne")
        return "scène"


class TestScore(unittest.TestCase):
    def test_bareme(self):
        self.assertEqual(score.calculer(0, 0, True), 1300)
        self.assertEqual(score.calculer(10, 3, False), 300)
        self.assertEqual(score.calculer(40, 10, False), 0)

    def test_potentiel_est_le_plafond(self):
        """Le potentiel affiché doit être le score qu'on peut encore obtenir.

        Il incluait pas le bonus de victoire : le bandeau annonçait 860 et le
        verdict 1160, un score au-dessus du maximum montré au joueur.
        """
        for questions, confrontations in ((0, 0), (5, 1), (10, 3)):
            with self.subTest(questions=questions, confrontations=confrontations):
                self.assertEqual(
                    score.potentiel(questions, confrontations),
                    score.calculer(questions, confrontations, True))

    def test_potentiel_ne_descend_pas_sous_zero(self):
        self.assertEqual(score.potentiel(40, 10), 0)

    def test_negatif_refuse(self):
        with self.assertRaises(ValueError):
            score.calculer(-1, 0, False)


class TestAffaire(unittest.TestCase):
    def test_valide(self):
        self.assertEqual(len(Affaire.depuis_dict(donnees_affaire()).suspects), 4)

    def test_coupable_inconnu(self):
        with self.assertRaises(AffaireInvalide):
            Affaire.depuis_dict(donnees_affaire(coupable="Zorro"))

    def test_trois_suspects(self):
        with self.assertRaises(AffaireInvalide):
            Affaire.depuis_dict(donnees_affaire(noms=("Alice", "Bob", "Chloé")))

    def test_champ_vide(self):
        d = donnees_affaire()
        d["suspects"][0]["alibi"] = "   "
        with self.assertRaises(AffaireInvalide):
            Affaire.depuis_dict(d)


class TestPartie(unittest.TestCase):
    def setUp(self):
        self.fournisseur = FauxFournisseur()
        self.partie = Partie(affaire=Affaire.depuis_dict(donnees_affaire()),
                             fournisseur=self.fournisseur)

    def test_interroger_incremente(self):
        self.partie.interroger("Bob", "Où étais-tu ?")
        self.assertEqual(self.partie.questions, 1)
        self.assertEqual(len(self.partie.historique["Bob"]), 1)

    def test_echec_non_decompte(self):
        self.partie.fournisseur = FauxFournisseur(echouer=True)
        with self.assertRaises(RuntimeError):
            self.partie.interroger("Bob", "Où ?")
        self.assertEqual(self.partie.questions, 0)

    def test_accuser_juste(self):
        verdict = self.partie.accuser("Alice")
        self.assertTrue(verdict.gagne)
        self.assertEqual(verdict.score, 1300)

    def test_accuser_faux(self):
        verdict = self.partie.accuser("Bob")
        self.assertFalse(verdict.gagne)
        self.assertEqual(verdict.coupable, "Alice")

    def test_apres_verdict(self):
        self.partie.accuser("Alice")
        with self.assertRaises(CoupImpossible):
            self.partie.interroger("Bob", "Encore ?")

    def test_confrontation_soi_meme(self):
        with self.assertRaises(CoupImpossible):
            self.partie.confronter("Bob", "Bob")


if __name__ == "__main__":
    unittest.main()
