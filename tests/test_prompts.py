"""Tests des prompts : variété par graine, formatage sans erreur."""
import unittest

from alibi import prompts


class TestAxes(unittest.TestCase):
    def test_chaque_axe_a_plusieurs_valeurs(self):
        for nom, valeurs in prompts.AXES.items():
            self.assertGreaterEqual(len(valeurs), 4, nom)

    def test_graines_differentes_donnent_des_lieux_differents(self):
        lieux = {prompts._axe("lieu", g) for g in range(len(prompts.AXES["lieu"]))}
        self.assertEqual(len(lieux), len(prompts.AXES["lieu"]))

    def test_graine_negative_ne_plante_pas(self):
        self.assertIn(prompts._axe("lieu", -5), prompts.AXES["lieu"])

    def test_grande_graine_ne_plante_pas(self):
        self.assertIn(prompts._axe("lieu", 10 ** 9), prompts.AXES["lieu"])


class TestMessages(unittest.TestCase):
    def test_messages_affaire_bien_formes(self):
        messages = prompts.messages_affaire(7)
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[1]["role"], "user")
        self.assertIn("7", messages[1]["content"])

    def test_aucun_placeholder_non_remplace(self):
        contenu = prompts.messages_affaire(3)[1]["content"]
        self.assertNotIn("{", contenu)
        self.assertNotIn("}", contenu)

    def test_graines_variees_donnent_des_prompts_varies(self):
        contenus = {prompts.messages_affaire(g)[1]["content"] for g in range(12)}
        self.assertGreater(len(contenus), 6)

    def test_contraintes_de_longueur_presentes(self):
        """La rapidité de génération dépend de ces contraintes."""
        systeme = prompts.SYSTEME_AFFAIRE
        self.assertIn("deux phrases", systeme)
        self.assertIn("15 mots maximum", systeme)


if __name__ == "__main__":
    unittest.main()
