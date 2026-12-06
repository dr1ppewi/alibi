"""Tests des archives : chargement, écriture atomique, repli hors ligne."""
import json
import tempfile
import unittest
from pathlib import Path

from alibi import archives
from alibi.modele import Affaire


def donnees(titre="T", coupable="Alice"):
    return {"titre": titre, "lieu": "L", "victime": "V", "heure": "H", "resume": "R",
            "coupable": coupable,
            "suspects": [{"nom": n, "role": "r", "personnalite": "p", "alibi": "a",
                          "secret": "s", "sait": "i"}
                         for n in ("Alice", "Bob", "Chloé", "Dan")]}


class TestCharger(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = Path(self.dossier.name) / "affaires.json"

    def tearDown(self):
        self.dossier.cleanup()

    def test_fichier_absent(self):
        self.assertEqual(archives.charger(self.chemin), [])

    def test_json_corrompu(self):
        self.chemin.write_text("{ pas du json", encoding="utf-8")
        self.assertEqual(archives.charger(self.chemin), [])

    def test_pas_une_liste(self):
        self.chemin.write_text('{"titre": "T"}', encoding="utf-8")
        self.assertEqual(archives.charger(self.chemin), [])

    def test_entree_invalide_ignoree(self):
        self.chemin.write_text(json.dumps([donnees(), {"titre": "incomplet"}]),
                               encoding="utf-8")
        affaires = archives.charger(self.chemin)
        self.assertEqual(len(affaires), 1)
        self.assertEqual(affaires[0].titre, "T")

    def test_chemin_par_defaut_est_absolu(self):
        """Le mode hors ligne doit marcher depuis n'importe quel dossier."""
        self.assertTrue(archives.FICHIER.is_absolute())
        self.assertTrue(archives.FICHIER.is_file())


class TestEnregistrer(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = Path(self.dossier.name) / "sous" / "affaires.json"

    def tearDown(self):
        self.dossier.cleanup()

    def test_aller_retour(self):
        affaire = Affaire.depuis_dict(donnees("Le retour"))
        archives.enregistrer([affaire], self.chemin)
        relues = archives.charger(self.chemin)
        self.assertEqual(len(relues), 1)
        self.assertEqual(relues[0].titre, "Le retour")
        self.assertEqual(relues[0].coupable, "Alice")

    def test_cree_le_dossier_parent(self):
        archives.enregistrer([Affaire.depuis_dict(donnees())], self.chemin)
        self.assertTrue(self.chemin.is_file())

    def test_aucun_fichier_temporaire_restant(self):
        archives.enregistrer([Affaire.depuis_dict(donnees())], self.chemin)
        restants = list(self.chemin.parent.glob("*.tmp"))
        self.assertEqual(restants, [])

    def test_ecrasement_atomique(self):
        archives.enregistrer([Affaire.depuis_dict(donnees("un"))], self.chemin)
        archives.enregistrer([Affaire.depuis_dict(donnees("deux"))], self.chemin)
        self.assertEqual(archives.charger(self.chemin)[0].titre, "deux")


class TestRepondre(unittest.TestCase):
    def setUp(self):
        self.suspect = Affaire.depuis_dict(donnees()).suspect("Alice")

    def test_deux_mots_cles_renvoient_le_champ(self):
        """Le seuil est de deux mots communs : un seul ne suffit pas."""
        self.suspect = type(self.suspect)(
            nom="Alice", role="r", personnalite="p",
            alibi="Elle rangeait le séchoir de l'autre côté de la cour",
            secret="s", sait="i")
        # « rangeait » et « séchoir » sont deux mots du champ `alibi`
        reponse = archives.repondre_archive(
            self.suspect, "Vous rangeait le séchoir, n'est-ce pas ?")
        self.assertIn("séchoir", reponse)

    def test_un_seul_mot_cle_ne_suffit_pas(self):
        self.suspect = type(self.suspect)(
            nom="Alice", role="r", personnalite="p",
            alibi="Elle rangeait le séchoir de l'autre côté de la cour",
            secret="s", sait="i")
        reponse = archives.repondre_archive(self.suspect, "Parlez-moi du séchoir.")
        self.assertIn(reponse, archives.DEFLEXIONS)

    def test_question_hors_sujet_deflecte(self):
        reponse = archives.repondre_archive(self.suspect, "Quel temps fait-il ?")
        self.assertIn(reponse, archives.DEFLEXIONS)

    def test_mots_cles_ignore_les_mots_vides(self):
        self.assertEqual(archives.mots_cles("dans avec pour cette nuit"), set())


if __name__ == "__main__":
    unittest.main()
