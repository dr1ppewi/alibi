# ALIBI

Jeu de déduction : une IA invente une affaire criminelle, incarne les quatre suspects,
et se trahit en confrontation. Python 3.10+, Tkinter, bibliothèque standard uniquement.

## Lancer

Copier `.env.example` en `.env` et y mettre la clé. Le fichier est lu au démarrage
et ne remplace jamais une variable déjà posée dans l'environnement.

```ini
ALIBI_CLE=...
ALIBI_URL=https://api.zaino-ai.com/v1
ALIBI_MODELE=claude-smart
ALIBI_TIMEOUT=180
ALIBI_JSON=schema
```

```powershell
python -m alibi                 # jouer (cloud, repli archives si la clé manque)
python -m alibi archives        # hors ligne, sans clé
python -m alibi test            # autotests
python -m alibi generer --nombre 3
python -m alibi cout
```

`affaires_demo.json` contient douze affaires de secours : le mode `archives`
fonctionne sans clé ni réseau.

## Installer

```powershell
pip install .
alibi            # jouer
alibi archives   # hors ligne
alibi test       # autotests
```

Le paquet n'a aucune dépendance : bibliothèque standard uniquement, Tkinter inclus.
`affaires_demo.json` est embarqué dans le paquet, donc le mode hors ligne marche
depuis n'importe quel dossier.

## Fournisseur

Toute API compatible OpenAI (`/chat/completions`) convient. Réglage validé sur
`api.zaino-ai.com` :

| Modèle | Génération (médiane) | Qualité de jeu |
| --- | --- | --- |
| `claude-smart` | **26 s** | bon — retenu par défaut |
| `claude-fast` | 27 s | bon, un peu plus sec |
| `claude-frontier` | 35 s | meilleur, plus lent |

`claude-smart` est le compromis retenu : même qualité de confrontation que
`claude-frontier` sur les parties testées, pour un tiers de temps en moins.

Le mode `ALIBI_JSON=schema` est le seul qui fonctionne : `object` est rejeté par
le fournisseur (HTTP 400) et `aucun` produit des réponses tronquées.

Le fournisseur renvoie des 502 par intermittence. Le client réessaie avec un
repli exponentiel plus long sur les 5xx, et un disjoncteur à cooldown de 45 s
évite de bloquer la session entière après une mauvaise passe.

## Architecture

Le réseau, l'interface et les règles sont trois choses séparées. `moteur.py` ne connaît
ni Tkinter ni HTTP : il reçoit un `Fournisseur` (cloud ou archive) et rend des résultats.
C'est ce qui rend le moteur testable sans fenêtre ni réseau.

| Module | Rôle |
| --- | --- |
| `config.py` | `Config` depuis l'environnement et `.env` |
| `modele.py` | `Affaire`, `Suspect`, `Verdict` — gelés, validés à la construction |
| `score.py` | barème isolé |
| `prompts.py` | les 3 prompts + constructeurs de messages |
| `llm.py` | client HTTP : réessais, `Retry-After`, disjoncteur, `Usage` |
| `fournisseurs.py` | `FournisseurCloud` / `FournisseurArchive` |
| `archives.py` | repli hors ligne, réponses par mots-clés |
| `moteur.py` | `Partie` : interroger, confronter, accuser |
| `palmares.py` | top 10 persistant |
| `executeur.py` | un thread ouvrier + deux queues |
| `theme.py` | jetons de design : couleurs, polices, métriques, DPI |
| `rendu.py` | primitives de dessin sur Canvas + cache d'images |
| `ui.py` | vue Tkinter, un seul Canvas |
| `__main__.py` | argparse + câblage |

## Interface

Direction « le procès-verbal » : papier, copie carbone, fiches cartonnées,
tampon rouge. La maquette de référence est [`maquette/alibi.html`](maquette/alibi.html),
les prompts d'assets dans [`maquette/PROMPTS.md`](maquette/PROMPTS.md), et
l'audit de la refonte dans [`maquette/AUDIT.md`](maquette/AUDIT.md).

Tout est dessiné dans un `Canvas` unique : Tkinter ne sait pas faire de filets
d'un pixel, de coins nets ni de transparence, et les widgets natifs imposent
leur propre chrome.

Chaque fiche porte un **numéro de dossier** à la place d'un portrait : un
carton d'enquête porte un numéro, pas un visage, et les quatre portraits
livrés ne correspondaient de toute façon à aucun suspect d'une affaire
générée. Les assets restants (textures, logo, icônes, ambiances) sont
préparés par `outils/preparer_assets.py` (Pillow, build uniquement — le jeu
n'a aucune dépendance) et versionnés dans `assets/`.

## Barème

`score = max(0, 1000 − 40 × questions − 100 × confrontations + 300 si bonne accusation)`

Une question qui échoue n'est jamais décomptée.
