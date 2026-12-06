"""Tests de la lecture JSON : c'est le point de rupture avec les fournisseurs
qui tronquent les réponses ou les entourent de texte."""
import json
import unittest

from alibi.fournisseurs import extraire_json
from alibi.modele import AffaireInvalide


def affaire_json() -> dict:
    return {"titre": "T", "lieu": "L", "victime": "V", "heure": "H", "resume": "R",
            "coupable": "Alice",
            "suspects": [{"nom": n, "role": "r", "personnalite": "p", "alibi": "a",
                          "secret": "s", "sait": "i"}
                         for n in ("Alice", "Bob", "Chloé", "Dan")]}


class TestExtraireJson(unittest.TestCase):
    def test_json_propre(self):
        self.assertEqual(extraire_json(json.dumps(affaire_json()))["titre"], "T")

    def test_bloc_markdown(self):
        texte = "Voici l'affaire :\n```json\n" + json.dumps(affaire_json()) + "\n```\n"
        self.assertEqual(extraire_json(texte)["coupable"], "Alice")

    def test_texte_autour(self):
        texte = "Bien sûr ! " + json.dumps(affaire_json()) + " Voilà."
        self.assertEqual(extraire_json(texte)["lieu"], "L")

    def test_reponse_tronquee(self):
        """Le fournisseur coupe au milieu du dernier suspect."""
        complet = json.dumps(affaire_json(), ensure_ascii=False)
        tronque = complet[:complet.index('"Dan"') + 40]
        resultat = extraire_json(tronque)
        self.assertEqual(resultat["titre"], "T")
        self.assertGreaterEqual(len(resultat["suspects"]), 3)

    def test_troncature_dans_une_chaine(self):
        tronque = '{"titre": "Le piano du troisi'
        resultat = extraire_json(tronque)
        self.assertEqual(resultat["titre"], "Le piano du troisi")

    def test_virgule_finale(self):
        texte = '{"titre": "T", "lieu": "L",}'
        self.assertEqual(extraire_json(texte)["lieu"], "L")

    def test_vide(self):
        with self.assertRaises(AffaireInvalide):
            extraire_json("")

    def test_aucun_objet(self):
        with self.assertRaises(AffaireInvalide):
            extraire_json("Je ne peux pas répondre à cette demande.")

    def test_guillemet_echappe(self):
        texte = '{"titre": "Il a dit \\"non\\"", "lieu": "L"}'
        self.assertEqual(extraire_json(texte)["titre"], 'Il a dit "non"')


if __name__ == "__main__":
    unittest.main()
