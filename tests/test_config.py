"""Tests de la configuration : lecture du .env, priorité de l'environnement."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from alibi import config as module_config
from alibi.config import Config

VARIABLES = ("ALIBI_CLE", "ALIBI_URL", "ALIBI_MODELE", "ALIBI_TIMEOUT", "ALIBI_JSON")


class TestChargerEnv(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = Path(self.dossier.name) / ".env"
        self._sauvegarde = {v: os.environ.pop(v, None) for v in VARIABLES}

    def tearDown(self):
        for variable, valeur in self._sauvegarde.items():
            os.environ.pop(variable, None)
            if valeur is not None:
                os.environ[variable] = valeur
        self.dossier.cleanup()

    def ecrire(self, texte):
        self.chemin.write_text(texte, encoding="utf-8")

    def test_lit_les_valeurs(self):
        self.ecrire("ALIBI_CLE=abc\nALIBI_MODELE=test\n")
        module_config._charger_env(self.chemin)
        self.assertEqual(os.environ["ALIBI_CLE"], "abc")
        self.assertEqual(os.environ["ALIBI_MODELE"], "test")

    def test_ignore_commentaires_et_lignes_vides(self):
        self.ecrire("# commentaire\n\nALIBI_CLE=abc\n")
        module_config._charger_env(self.chemin)
        self.assertEqual(os.environ["ALIBI_CLE"], "abc")

    def test_retire_les_guillemets(self):
        self.ecrire('ALIBI_CLE="abc"\nALIBI_URL=\'https://x.test\'\n')
        module_config._charger_env(self.chemin)
        self.assertEqual(os.environ["ALIBI_CLE"], "abc")
        self.assertEqual(os.environ["ALIBI_URL"], "https://x.test")

    def test_environnement_prioritaire(self):
        os.environ["ALIBI_CLE"] = "depuis-env"
        self.ecrire("ALIBI_CLE=depuis-fichier\n")
        module_config._charger_env(self.chemin)
        self.assertEqual(os.environ["ALIBI_CLE"], "depuis-env")

    def test_fichier_absent_silencieux(self):
        module_config._charger_env(Path(self.dossier.name) / "absent.env")
        self.assertNotIn("ALIBI_CLE", os.environ)

    def test_valeur_contenant_un_egal(self):
        self.ecrire("ALIBI_CLE=abc=def\n")
        module_config._charger_env(self.chemin)
        self.assertEqual(os.environ["ALIBI_CLE"], "abc=def")


class TestConfig(unittest.TestCase):
    def test_defauts(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(module_config, "_charger_env"):
            config = Config.depuis_env()
        self.assertEqual(config.modele, "claude-smart")
        self.assertEqual(config.timeout, 180)
        self.assertEqual(config.mode_json, "schema")
        self.assertIn("zaino-ai.com", config.url)

    def test_utilisable(self):
        self.assertTrue(Config(cle="k", url="https://x", modele="m").utilisable)
        self.assertFalse(Config(cle="", url="https://x", modele="m").utilisable)

    def test_url_sans_slash_final(self):
        with mock.patch.dict(os.environ, {"ALIBI_URL": "https://x.test/v1/"},
                             clear=True), \
                mock.patch.object(module_config, "_charger_env"):
            self.assertEqual(Config.depuis_env().url, "https://x.test/v1")


if __name__ == "__main__":
    unittest.main()
