"""Point d'entrée : python -m alibi [jouer|archives|generer|test|cout]."""
from __future__ import annotations

import argparse
import sys

from . import archives
from .config import Config
from .fournisseurs import FournisseurArchive, FournisseurCloud
from .llm import ClientLLM, ErreurLLM
from .modele import AffaireInvalide


def _fournisseur(config: Config, forcer_archive: bool, graine: int | None = None):
    if forcer_archive:
        affaires = archives.charger()
        if not affaires:
            sys.exit("Aucune archive : lance « python -m alibi generer ».")
        return FournisseurArchive(affaires, graine)
    client = ClientLLM(config)
    if client.disponible:
        return FournisseurCloud(client)
    affaires = archives.charger()
    if affaires:
        print("Clé absente ou invalide : bascule sur les archives.", file=sys.stderr)
        return FournisseurArchive(affaires, graine)
    sys.exit("Clé API absente et aucune archive disponible.")


def _fabrique(fournisseur, graine):
    def fabriquer():
        try:
            return fournisseur.generer_affaire(graine or 0)
        except (ErreurLLM, AffaireInvalide) as erreur:
            secours = archives.charger()
            if not secours:
                raise
            print(f"Génération ratée ({erreur}) : affaire d'archive.", file=sys.stderr)
            return FournisseurArchive(secours).generer_affaire(graine or 0)
    return fabriquer


def commande_jouer(config: Config, forcer_archive: bool, graine) -> int:
    import tkinter as tk
    from . import theme
    from .ui import Application
    theme.rendre_dpi_aware()          # avant tk.Tk(), sinon le texte est flou
    fournisseur = _fournisseur(config, forcer_archive, graine)
    racine = tk.Tk()
    Application(racine, fournisseur, _fabrique(fournisseur, graine))
    racine.mainloop()
    return 0


def commande_generer(config: Config, nombre: int) -> int:
    client = ClientLLM(config)
    if not client.disponible:
        sys.exit("Clé API absente : impossible de générer les archives.")
    cloud = FournisseurCloud(client)
    obtenues = archives.charger()
    for i in range(nombre):
        print(f"Génération {i + 1}/{nombre}…", flush=True)
        try:
            obtenues.append(cloud.generer_affaire(i))
            archives.enregistrer(obtenues)
        except (ErreurLLM, AffaireInvalide) as erreur:
            print(f"  ignorée : {erreur}")
    print(f"{len(obtenues)} affaire(s) dans affaires_demo.json — {client.usage}")
    return 0 if obtenues else 1


def main(argv=None) -> int:
    analyseur = argparse.ArgumentParser(prog="alibi",
                                        description="ALIBI — jeu de déduction")
    analyseur.add_argument("commande", nargs="?", default="jouer",
                           choices=["jouer", "archives", "generer", "test", "cout"])
    analyseur.add_argument("--graine", type=int, default=None)
    analyseur.add_argument("--nombre", type=int, default=3)
    options = analyseur.parse_args(argv)
    config = Config.depuis_env()

    if options.commande == "test":
        import unittest
        suite = unittest.defaultTestLoader.discover("tests")
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    if options.commande == "generer":
        return commande_generer(config, options.nombre)
    if options.commande == "cout":
        # Mesures réelles sur api.zaino-ai.com, décembre 2026 : une partie
        # complète (génération + 4 questions + 1 confrontation) tourne autour
        # de 5 300 jetons, dont ~4 300 à la génération.
        print(f"Modèle {config.modele} — une partie ≈ 5 appels, "
              f"≈ 5 300 jetons au total (dont ~4 300 pour la génération).\n"
              f"Génération mesurée : médiane 26 s, min 21 s, max 39 s.")
        return 0
    return commande_jouer(config, options.commande == "archives", options.graine)


def cli() -> None:
    """Point d'entrée du script console `alibi`.

    On passe `sys.argv[1:]` explicitement : certains lanceurs Windows
    transmettent le chemin de l'exécutable dans argv, ce qui ferait échouer
    argparse sur un choix invalide.
    """
    sys.exit(main(sys.argv[1:]))


if __name__ == "__main__":
    cli()
