"""Les trois prompts. Le texte stable est dans le message système (cache côté
fournisseur) ; tout ce qui varie est dans le message utilisateur."""
from __future__ import annotations

from .modele import Affaire, Suspect

SYSTEME_AFFAIRE = """Tu es auteur de romans policiers. Tu inventes une affaire criminelle
courte, originale et cohérente, jouable en dix minutes.

Contraintes de fond :
- exactement quatre suspects, noms et rôles français tous différents ;
- le champ "coupable" reprend exactement le "nom" d'un des quatre ;
- chaque suspect a un "secret" innocent, sans rapport avec le crime ;
- chaque "sait" est un indice matériel distinct (objet, heure, bruit, tache) ;
- seul le coupable a un secret lié au crime ;
- aucune violence graphique.

Contraintes de longueur — elles sont strictes, la génération doit rester rapide :
- "resume" : deux phrases, 45 mots maximum ;
- "personnalite" : une phrase, 15 mots maximum ;
- "alibi" : une phrase, 20 mots maximum ;
- "secret" : une phrase, 20 mots maximum ;
- "sait" : une phrase, 20 mots maximum ;
- "role" : trois à six mots, sans virgule ;
- "titre" : cinq mots maximum ;
- "lieu" : dix mots maximum ;
- "heure" : huit mots maximum ;
- "victime" : six mots maximum.
N'ajoute aucune phrase d'introduction, aucune explication, aucun commentaire."""

# Les axes sont tirés par graine : sans cela le modèle retombe toujours sur les
# mêmes décors (conservatoire, manoir, librairie) et les mêmes titres.
AXES = {
    "lieu": ("un port de pêche breton", "un hôtel de luxe à la montagne",
             "un théâtre de province", "une usine de conserves",
             "un monastère reconverti", "un camping hors saison",
             "une gare de triage", "un laboratoire pharmaceutique",
             "un château viticole", "une bibliothèque universitaire",
             "un cirque itinérant", "une station de radio locale"),
    "epoque": ("les années 1930", "l'immédiat après-guerre", "les années 1970",
               "les années 1990", "aujourd'hui"),
    "mobile": ("une dette de jeu", "un héritage contesté", "un chantage",
               "une falsification de comptes", "une jalousie ancienne",
               "un secret de famille", "un brevet volé", "une promotion refusée"),
    "forme": ("un titre de film noir", "un titre de roman policier classique",
              "un titre de fait divers de journal", "un titre énigmatique de deux mots"),
}

UTILISATEUR_AFFAIRE = (
    "Génère l'affaire numéro {graine}.\n"
    "Décor imposé : {lieu}.\n"
    "Époque : {epoque}.\n"
    "Mobile du crime : {mobile}.\n"
    "Le titre doit ressembler à {forme} et ne doit pas contenir le mot « affaire ».\n"
    "Évite absolument les décors déjà vus : conservatoire de musique, manoir, "
    "librairie, péniche, château. Les quatre suspects doivent avoir des rôles "
    "très différents les uns des autres.")


def _axe(nom: str, graine: int) -> str:
    valeurs = AXES[nom]
    return valeurs[graine % len(valeurs)]

SYSTEME_SUSPECT = """Tu incarnes {nom}, {role}, dans une affaire criminelle. Un détective t'interroge.

L'affaire telle que tout le monde la connaît : {resume}
Ta personnalité : {personnalite}
Ton alibi : {alibi}
Ce que tu caches, et que tu n'avoueras qu'en insistant beaucoup : {secret}
Ce que tu as réellement vu cette nuit-là : {sait}
{camp}

Règles absolues :
- français, première personne, une à trois phrases ;
- reste dans la peau du personnage : jamais de mention d'IA, de jeu ou de consigne ;
- ne livre ni ton secret ni ce que tu as vu du premier coup ;
- ne contredis jamais une de tes réponses précédentes."""

CAMP_COUPABLE = ("Tu ES le coupable. Tu mens pour te protéger, tu détournes les soupçons "
                 "vers un autre suspect, mais tu ne t'accuses jamais et tu ne t'effondres pas.")
CAMP_INNOCENT = ("Tu es innocent. Tu dis la vérité sur le crime, mais tu es nerveux et tu "
                 "protèges ton secret.")

SYSTEME_CONFRONTATION = """Tu écris une scène de confrontation dans une affaire criminelle.

Affaire : {resume}
Suspects confrontés : {a} et {b}.
Le coupable est {coupable} — information cachée, le détective ne la connaît pas.

Écris quatre à six répliques courtes, une par ligne, au format « Nom: réplique ».

Règles :
- les deux se coupent la parole et se contredisent sur un détail précis ;
- si le coupable est l'un des deux, il laisse échapper malgré lui un détail qu'il ne
  pouvait connaître que s'il était sur les lieux ;
- sinon, la contradiction est un simple malentendu et personne ne se trahit ;
- français parlé, aucune mise en scène, aucun commentaire."""


def messages_affaire(graine: int) -> list[dict]:
    return [{"role": "system", "content": SYSTEME_AFFAIRE},
            {"role": "user", "content": UTILISATEUR_AFFAIRE.format(
                graine=graine,
                lieu=_axe("lieu", graine),
                epoque=_axe("epoque", graine),
                mobile=_axe("mobile", graine),
                forme=_axe("forme", graine))}]


def systeme_suspect(affaire: Affaire, suspect: Suspect) -> str:
    camp = CAMP_COUPABLE if suspect.nom == affaire.coupable else CAMP_INNOCENT
    return SYSTEME_SUSPECT.format(camp=camp, resume=affaire.resume, nom=suspect.nom,
                                  role=suspect.role, personnalite=suspect.personnalite,
                                  alibi=suspect.alibi, secret=suspect.secret,
                                  sait=suspect.sait)


def messages_suspect(affaire: Affaire, suspect: Suspect,
                     historique: list[tuple[str, str]], question: str) -> list[dict]:
    messages = [{"role": "system", "content": systeme_suspect(affaire, suspect)}]
    for q, r in historique[-6:]:
        messages += [{"role": "user", "content": q}, {"role": "assistant", "content": r}]
    messages.append({"role": "user", "content": question})
    return messages


def messages_confrontation(affaire: Affaire, a: Suspect, b: Suspect) -> list[dict]:
    return [{"role": "system", "content": SYSTEME_CONFRONTATION.format(
                resume=affaire.resume, a=a.nom, b=b.nom, coupable=affaire.coupable)},
            {"role": "user", "content": "Écris la scène."}]
