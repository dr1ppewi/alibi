"""Tests du client : disjoncteur, réessais, classification des erreurs.
Aucun réseau : `_une_requete` est remplacé."""
import unittest
from unittest import mock

from alibi.config import Config
from alibi.llm import ClientLLM, ErreurFatale, ErreurLLM


def config(**kw) -> Config:
    base = dict(cle="k", url="https://exemple.test/v1", modele="m",
                timeout=5, essais=3, mode_json="schema")
    base.update(kw)
    return Config(**base)


class TestDisjoncteur(unittest.TestCase):
    def setUp(self):
        self.client = ClientLLM(config())
        self.client.PAUSE = 0.01
        # les réessais dorment : on neutralise l'attente pour garder la suite rapide
        self._sommeil = mock.patch("alibi.llm.time.sleep")
        self._sommeil.start()
        self.addCleanup(self._sommeil.stop)

    def test_succes_remet_le_compteur_a_zero(self):
        with mock.patch.object(self.client, "_une_requete", return_value="ok"):
            self.client.chat([{"role": "user", "content": "x"}])
        self.assertEqual(self.client._echecs, 0)
        self.assertTrue(self.client.disponible)

    def test_un_appel_rate_n_ouvre_pas_le_disjoncteur(self):
        """Trois tentatives ratées = un appel raté, pas trois."""
        with mock.patch.object(self.client, "_une_requete",
                               side_effect=ErreurLLM("HTTP 502")):
            with self.assertRaises(ErreurLLM):
                self.client.chat([{"role": "user", "content": "x"}])
        self.assertEqual(self.client._echecs, 1)
        self.assertTrue(self.client.disponible)

    def test_trois_appels_rates_ouvrent_le_disjoncteur(self):
        with mock.patch.object(self.client, "_une_requete",
                               side_effect=ErreurLLM("HTTP 502")):
            for _ in range(3):
                with self.assertRaises(ErreurLLM):
                    self.client.chat([{"role": "user", "content": "x"}])
        self.assertFalse(self.client.disponible)

    def test_le_disjoncteur_se_referme(self):
        self.client._ouvrir()
        self.assertFalse(self.client.disponible)
        self.client._repos_jusqua = 0.0
        self.assertTrue(self.client.disponible)

    def test_erreur_fatale_coupe_pour_de_bon(self):
        with mock.patch.object(self.client, "_une_requete",
                               side_effect=ErreurFatale("HTTP 401")):
            with self.assertRaises(ErreurFatale):
                self.client.chat([{"role": "user", "content": "x"}])
        self.assertFalse(self.client.disponible)

    def test_indisponible_leve_sans_appeler(self):
        self.client._repos_jusqua = float("inf")
        with mock.patch.object(self.client, "_une_requete") as faux:
            with self.assertRaises(ErreurLLM):
                self.client.chat([{"role": "user", "content": "x"}])
        faux.assert_not_called()


class TestFormat(unittest.TestCase):
    def test_schema(self):
        client = ClientLLM(config(mode_json="schema"))
        self.assertEqual(client._format({"type": "object"})["type"], "json_schema")

    def test_object(self):
        client = ClientLLM(config(mode_json="object"))
        self.assertEqual(client._format({"type": "object"}), {"type": "json_object"})

    def test_aucun(self):
        client = ClientLLM(config(mode_json="aucun"))
        self.assertEqual(client._format({"type": "object"}), {})


if __name__ == "__main__":
    unittest.main()
