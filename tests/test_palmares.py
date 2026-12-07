"""Tests du palmarès : tri, troncature, entrées corrompues."""
import json
import tempfile
import unittest
from pathlib import Path

from alibi import palmares
from alibi.modele import Verdict


def entree(score, secondes=10, gagne=True, titre="T"):
    return {"score": score, "gagne": gagne, "secondes": secondes,
            "titre": titre, "date": "2026-01-01 00:00"}


class TestLire(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = Path(self.dossier.name) / "palmares.json"

    def tearDown(self):
        self.dossier.cleanup()

    def ecrire(self, contenu):
        self.chemin.write_text(json.dumps(contenu), encoding="utf-8")

    def test_fichier_absent(self):
        self.assertEqual(palmares.lire(self.chemin), [])

    def test_json_corrompu(self):
        self.chemin.write_text("nope", encoding="utf-8")
        self.assertEqual(palmares.lire(self.chemin), [])

    def test_tri_par_score_puis_duree(self):
        self.ecrire([entree(100, 50), entree(300, 20), entree(300, 10)])
        resultat = palmares.lire(self.chemin)
        self.assertEqual([e["score"] for e in resultat], [300, 300, 100])
        self.assertEqual(resultat[0]["secondes"], 10)

    def test_troncature(self):
        self.ecrire([entree(i) for i in range(30)])
        self.assertEqual(len(palmares.lire(self.chemin)), palmares.TAILLE)

    def test_score_en_chaine_ignore(self):
        """Un fichier édité à la main ne doit pas faire planter le tri."""
        self.ecrire([entree(100), {"score": "abc", "gagne": True, "secondes": 1,
                                   "titre": "x", "date": "d"}])
        resultat = palmares.lire(self.chemin)
        self.assertEqual(len(resultat), 1)
        self.assertEqual(resultat[0]["score"], 100)

    def test_champ_manquant_ignore(self):
        self.ecrire([entree(100), {"score": 50}])
        self.assertEqual(len(palmares.lire(self.chemin)), 1)

    def test_bool_pour_score_ignore(self):
        self.ecrire([{"score": True, "gagne": True, "secondes": 1,
                      "titre": "x", "date": "d"}])
        self.assertEqual(palmares.lire(self.chemin), [])


class TestEnregistrer(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = Path(self.dossier.name) / "palmares.json"

    def tearDown(self):
        self.dossier.cleanup()

    def test_ajoute_et_trie(self):
        palmares.enregistrer(Verdict(True, 500, 30, "A"), "un", self.chemin)
        palmares.enregistrer(Verdict(True, 900, 20, "A"), "deux", self.chemin)
        entrees = palmares.lire(self.chemin)
        self.assertEqual(entrees[0]["score"], 900)
        self.assertEqual(entrees[0]["titre"], "deux")

    def test_garde_les_dix_meilleurs(self):
        for i in range(15):
            palmares.enregistrer(Verdict(True, i * 10, 5, "A"), f"t{i}", self.chemin)
        entrees = palmares.lire(self.chemin)
        self.assertEqual(len(entrees), palmares.TAILLE)
        self.assertEqual(entrees[0]["score"], 140)

    def test_fichier_illisible_ne_plante_pas(self):
        self.chemin.write_text("corrompu", encoding="utf-8")
        palmares.enregistrer(Verdict(True, 100, 5, "A"), "t", self.chemin)
        self.assertEqual(len(palmares.lire(self.chemin)), 1)

    def test_chemin_par_defaut_resolu_a_l_appel(self):
        """`FICHIER` doit être lu à l'appel, pas figé dans la signature.

        Sinon un test ne peut pas rediriger le palmarès vers un fichier
        temporaire : il écrirait dans les données du joueur. C'est
        exactement ce qui est arrivé — les tests de la vue laissaient des
        parties à 0 seconde dans `palmares.json`.
        """
        ancien = palmares.FICHIER
        palmares.FICHIER = self.chemin
        try:
            palmares.enregistrer(Verdict(True, 700, 12, "A"), "redirigé")
            self.assertEqual(len(palmares.lire()), 1)
            self.assertEqual(palmares.lire()[0]["titre"], "redirigé")
        finally:
            palmares.FICHIER = ancien


if __name__ == "__main__":
    unittest.main()
