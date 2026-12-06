# ALIBI — dossier de présentation

Support de soutenance. Chaque section = une diapositive, avec ce qu'on montre
et ce qu'on dit. Durée visée : 10 à 12 minutes.

---

## Diapo 1 — Le pitch

**À l'écran**

> **ALIBI**
> Une IA invente un crime. Elle joue les quatre suspects.
> Elle se trahit en confrontation.

**À dire**

C'est un jeu de déduction. Le joueur est un inspecteur. Il n'y a pas de scénario
écrit à l'avance : à chaque partie, une IA invente une affaire criminelle
complète — un titre, un lieu, une victime, quatre suspects, un coupable — puis
elle incarne chacun des quatre suspects quand on les interroge.

Le joueur doit trouver le coupable en posant des questions et en confrontant les
suspects deux par deux. Ce qui rend le jeu intéressant, c'est que **l'IA connaît
la vérité et le joueur non**. Elle doit mentir sans se contredire, et elle finit
par lâcher un détail qu'elle ne devrait pas connaître.

---

## Diapo 2 — Le concept en une phrase

**À l'écran**

> Un jeu où l'adversaire n'est pas scripté : il est généré.

**À dire**

Dans un jeu d'enquête classique, tout est écrit. Le coupable est dans un fichier,
les répliques sont dans un fichier, et la deuxième partie est identique à la
première.

Ici, il n'y a **aucun contenu écrit à la main**. Les deux seules affaires
présentes dans le projet sont un filet de sécurité pour jouer hors ligne. Tout le
reste — l'affaire, les personnalités, les alibis, les secrets, les réponses,
les scènes de confrontation — est produit par un modèle de langage au moment où
on joue.

Conséquence : chaque partie est différente, et le joueur ne peut pas apprendre
par cœur.

---

## Diapo 3 — Comment on joue

**À l'écran** — capture de l'interface, ou la maquette `maquette/alibi.html`

```
┌──────────────────────────────────────────────────────────────┐
│ PV N° 0042 │ Le piano du troisième étage │ POTENTIEL  QUESTIONS│
├──────────────────────────────────────────────────────────────┤
│ FICHES            4 SUSPECTS │ TRANSCRIPTION                 │
│ ┌────┐ ┌────┐                │  SYSTÈME  L'IA invente…       │
│ │ 01 │ │ 02 │                │  VOUS     Pourquoi la clé…    │
│ └────┘ └────┘                │  HÉLÈNE   Je ne sais pas…     │
│ ┌────┐ ┌────┐                │                               │
│ │ 03 │ │ 04 │                │                               │
│ └────┘ └────┘                ├───────────────────────────────┤
│ [CONFRONTER] [ACCUSER]       │ > Pose ta question…  [ENVOYER]│
└──────────────────────────────────────────────────────────────┘
```

**À dire** — la boucle de jeu, en quatre gestes :

1. **Lire l'affaire.** L'IA écrit le résumé du crime : qui est mort, où, quand,
   et ce que tout le monde sait.
2. **Interroger.** On clique sur une fiche suspect, on tape une question en
   français normal — « Où étiez-vous à minuit ? », « Pourquoi la porte était
   ouverte ? » — et le suspect répond à la première personne, en une à trois
   phrases.
3. **Confronter.** On sélectionne deux fiches et on clique « Confronter ».
   L'IA écrit une scène de quatre à six répliques où les deux se coupent la
   parole. Si le coupable est dans le duo, il laisse échapper un détail qu'il ne
   pouvait connaître que s'il était sur les lieux.
4. **Accuser.** On désigne un nom. Verdict immédiat, score, et la partie entre
   au palmarès.

**Le barème** — il est volontairement simple, et il crée la tension :

```
score = max(0, 1000 − 40 × questions − 100 × confrontations + 300 si bonne accusation)
```

Chaque question coûte 40 points, chaque confrontation 100. On peut donc gagner
en posant beaucoup de questions, mais le score s'effondre. Il faut être
**efficace**, pas bavard. Une question qui échoue techniquement n'est jamais
décomptée.

---

## Diapo 4 — L'idée technique centrale : l'information asymétrique

**À l'écran**

```
        CE QUE L'IA SAIT                    CE QUE LE JOUEUR SAIT
   ┌────────────────────────┐          ┌────────────────────────┐
   │ qui est le coupable    │          │ le résumé du crime     │
   │ le secret de chacun    │          │ les noms et les rôles  │
   │ ce que chacun a vu     │          │ les alibis déclarés    │
   └────────────────────────┘          └────────────────────────┘
              ▲                                    ▲
              └────────── même écran ──────────────┘
```

**À dire**

C'est le cœur du projet, et c'est ce qu'il faut retenir.

Le modèle reçoit, pour chaque suspect, **tout** : son rôle, sa personnalité, son
alibi, son secret innocent, et ce qu'il a réellement vu cette nuit-là. Il sait
aussi qui est le coupable.

Mais les consignes lui interdisent de livrer ces informations d'un coup :

> « ne livre ni ton secret ni ce que tu as vu du premier coup »

Donc le joueur doit **insister** pour obtenir un indice. Et comme le coupable
reçoit une consigne différente des innocents, il ment — mais il ment avec un
détail de trop.

C'est de la mécanique de jeu obtenue uniquement par le prompt. Pas une ligne de
code ne dit « le coupable doit se trahir » : c'est écrit en français dans le
prompt de confrontation.

---

## Diapo 5 — Les trois prompts

**À l'écran** — les trois blocs, résumés

| Prompt | Rôle | Ce qu'il produit |
| --- | --- | --- |
| `SYSTEME_AFFAIRE` | auteur de romans policiers | l'affaire complète, en JSON |
| `SYSTEME_SUSPECT` | acteur qui incarne un personnage | une réponse de 1 à 3 phrases |
| `SYSTEME_CONFRONTATION` | scénariste | une scène de 4 à 6 répliques |

**À dire**

Tout le jeu tient dans trois textes, dans `alibi/prompts.py`.

**1. Le prompt d'affaire.** Il demande exactement quatre suspects, des noms et
des rôles tous différents, un champ `coupable` qui reprend exactement le nom
d'un des quatre, un secret innocent par suspect, et un indice matériel distinct
par suspect. Il impose aussi des **limites de longueur strictes** : 45 mots pour
le résumé, 20 mots par champ de suspect, 6 mots pour le rôle.

**2. Le prompt de suspect.** C'est un prompt de jeu de rôle. Il contient
l'affaire telle que tout le monde la connaît, la personnalité du personnage, son
alibi, son secret, ce qu'il a vu — puis une des deux consignes de camp :

> **Coupable** : « Tu ES le coupable. Tu mens pour te protéger, tu détournes les
> soupçons vers un autre suspect, mais tu ne t'accuses jamais et tu ne
> t'effondres pas. »
>
> **Innocent** : « Tu es innocent. Tu dis la vérité sur le crime, mais tu es
> nerveux et tu protèges ton secret. »

**3. Le prompt de confrontation.** Il reçoit les deux noms et — information
cachée du joueur — l'identité du coupable. Il demande une scène où les deux se
contredisent sur un détail précis, et où le coupable, s'il est présent, laisse
échapper un détail qu'il ne pouvait pas connaître.

---

## Diapo 6 — Comment la conversation est injectée

**À l'écran**

```python
def messages_suspect(affaire, suspect, historique, question):
    messages = [{"role": "system", "content": systeme_suspect(affaire, suspect)}]
    for q, r in historique[-6:]:
        messages += [{"role": "user", "content": q},
                     {"role": "assistant", "content": r}]
    messages.append({"role": "user", "content": question})
    return messages
```

**À dire**

C'est ici que se joue la « mémoire » du personnage.

Chaque suspect a **son propre historique**, séparé des autres :
`historique: dict[str, list[tuple[str, str]]]`. Quand on interroge Hélène, on ne
renvoie au modèle que les échanges avec Hélène.

On renvoie les **six derniers** échanges, pas tout. Deux raisons : le coût en
jetons, et le fait qu'au-delà d'une dizaine d'échanges le modèle commence à
perdre le fil de toute façon.

Le résultat, c'est que le personnage reste cohérent : le prompt lui interdit de
contredire une réponse précédente, et l'historique lui donne les moyens de tenir
cette promesse. Si on lui a dit qu'on était dans la salle 12, il ne dira pas
trois questions plus tard qu'il n'y est jamais entré.

**Point important pour la soutenance** : on ne « stocke » pas de conversation
côté serveur. Le fournisseur est sans état. Tout l'état du jeu est dans l'objet
`Partie`, en mémoire, côté client.

---

## Diapo 7 — Obtenir du JSON fiable d'un modèle de langage

**À l'écran**

```
1. response_format = json_schema strict   → le fournisseur contraint la sortie
2. extraire_json()                        → 3 tentatives de récupération
   a. le texte tel quel
   b. le premier bloc { … } équilibré
   c. le bloc refermé de force (réponse tronquée)
3. Affaire.depuis_dict()                  → validation du domaine
```

**À dire**

Un modèle de langage produit du texte. Un jeu a besoin de données. C'est le
point le plus fragile du projet, et il a fallu trois filets.

**Filet 1 — la sortie structurée.** On envoie un schéma JSON complet dans
`response_format`. Le fournisseur contraint alors la génération à respecter ce
schéma. C'est le mode `ALIBI_JSON=schema`, et c'est le seul qui marche : le mode
`object` est rejeté en HTTP 400, et sans schéma les réponses arrivent tronquées.

**Filet 2 — la récupération.** Même avec un schéma, une réponse peut arriver
coupée en plein milieu. `extraire_json` essaie trois choses, de la plus stricte
à la plus indulgente : le texte brut, le premier bloc d'accolades équilibré, puis
le bloc **refermé de force** — on compte les guillemets et les accolades
ouvertes, on les referme, et si ça ne suffit pas on recule de virgule en virgule
pour retirer la dernière paire clé/valeur incomplète.

**Filet 3 — la validation du domaine.** `Affaire.depuis_dict` vérifie que chaque
champ est une chaîne non vide, qu'il y a exactement quatre suspects, que les
noms sont distincts, et que le coupable est bien l'un des quatre. Si ce n'est
pas le cas, on rejette et on régénère une fois.

Les trois couches sont indépendantes : le client HTTP ne sait pas ce qu'est une
affaire, et le modèle du domaine ne sait pas ce qu'est du JSON.

---

## Diapo 8 — Éviter que l'IA se répète

**À l'écran**

```python
AXES = {
    "lieu":   ("un port de pêche breton", "un hôtel de luxe à la montagne",
               "un théâtre de province", "une usine de conserves", …),
    "epoque": ("les années 1930", "l'immédiat après-guerre", …),
    "mobile": ("une dette de jeu", "un héritage contesté", …),
    "forme":  ("un titre de film noir", "un titre énigmatique de deux mots", …),
}
```

**À dire**

Problème observé en vrai : deux générations consécutives ont donné le même
titre, « La Fausse Note ». Un modèle de langage a des **attracteurs** — sans
contrainte, il retombe toujours sur les mêmes décors : le conservatoire, le
manoir, la librairie.

Solution : on ne laisse pas le modèle choisir le décor. On tire quatre axes
**par graine** — le lieu, l'époque, le mobile, la forme du titre — avec un
simple modulo sur la graine. On les injecte dans le message utilisateur comme
des contraintes, et on ajoute une liste de décors explicitement à éviter.

Résultat vérifié sur trois graines : hôtel de montagne en 1946, théâtre
municipal, conserverie en 1994. Aucune répétition.

C'est un principe général : **ce qu'on peut décider en code, on ne le demande pas
au modèle.**

---

## Diapo 9 — La latence : le vrai problème

**À l'écran**

| | Avant | Après |
| --- | --- | --- |
| Sortie du modèle | ~3 000 caractères | ~1 150 caractères |
| Temps de génération (médiane) | 65 s | **26 s** |
| Minimum / maximum | 38 s / 231 s | 21 s / 39 s |

**À dire**

Une génération d'affaire prenait entre 38 et 231 secondes. Le joueur attendait
devant un écran vide. C'est rédhibitoire.

La cause : le modèle écrivait des paragraphes entiers. La correction n'est pas
technique, elle est **rédactionnelle** : on a mis des limites de longueur
chiffrées dans le prompt — 45 mots pour le résumé, 20 mots par champ, 6 mots
pour le rôle. La sortie est passée de 3 000 à 1 150 caractères, et la qualité de
jeu est intacte : les quatre indices restent distincts et la confrontation fait
toujours se trahir le coupable.

Trois modèles ont été mesurés sur le même fournisseur :

| Modèle | Génération (médiane) | Qualité |
| --- | --- | --- |
| `claude-smart` | **26 s** | bon — retenu par défaut |
| `claude-fast` | 27 s | bon, un peu plus sec |
| `claude-frontier` | 35 s | meilleur, plus lent |

`claude-smart` est le compromis retenu : même qualité de confrontation sur les
parties testées, un tiers de temps en moins.

---

## Diapo 10 — L'architecture : trois couches qui s'ignorent

**À l'écran**

```
   ui.py  ──────────►  moteur.py  ──────────►  fournisseurs.py
  (Tkinter)            (règles)                 ├── FournisseurCloud  ──► llm.py ──► HTTP
   aucune règle        ni Tkinter                └── FournisseurArchive ──► archives.py
                       ni HTTP
```

**À dire**

C'est la décision d'architecture qui rend le projet tenable.

`moteur.py` — l'objet `Partie` — ne connaît **ni Tkinter ni HTTP**. Il reçoit un
`Fournisseur`, qui est un `Protocol` Python : trois méthodes, `generer_affaire`,
`repondre`, `confronter`. Il ne sait pas d'où vient la réponse.

Il y a deux implémentations de ce contrat :

- `FournisseurCloud` — appelle la vraie API ;
- `FournisseurArchive` — répond hors ligne, par correspondance de mots-clés.

**Le repli hors ligne n'est pas un `if` dans le moteur : c'est un objet.** On
remplace le fournisseur, le moteur ne change pas d'une ligne.

Conséquence concrète : **70 tests tournent en 3 millisecondes, sans fenêtre et
sans réseau.** On peut tester toute la logique de jeu — le barème, les
compteurs, le refus d'une question vide, le fait qu'une panne ne soit jamais
décomptée — sans jamais appeler l'API.

---

## Diapo 11 — Le réseau : réessais et disjoncteur

**À l'écran**

```
3 échecs consécutifs  →  disjoncteur ouvert  →  pause de 45 s
502 / 503 / 504       →  repli exponentiel plus long (base 4 au lieu de 2)
400 / 401 / 403 / 404 →  erreur fatale, on n'insiste pas
429                   →  quota, réessai
```

**À dire**

Le fournisseur renvoie des 502 par intermittence. Sans protection, une mauvaise
passe bloque la session entière.

Trois mécanismes dans `llm.py` :

1. **Réessais avec repli exponentiel.** Trois tentatives, avec un délai qui
   double à chaque fois, plus un jitter aléatoire pour éviter que plusieurs
   clients retentent au même instant. Sur les 5xx, la base passe de 2 à 4 : le
   fournisseur sature, il lui faut plus de temps.
2. **Disjoncteur à cooldown.** Après trois *appels* ratés — pas trois
   tentatives, trois appels — le client se met en pause 45 secondes au lieu de
   rester mort pour toute la session. Il redevient utilisable tout seul.
3. **Distinction fatal / récupérable.** Une clé invalide ou un modèle inconnu
   (400, 401, 403, 404) est une `ErreurFatale` : on n'insiste pas, on coupe. Un
   502 est récupérable : on réessaie.

Il y a aussi un **thread ouvrier unique** (`executeur.py`). La version
précédente lançait un thread par appel : rafale de requêtes simultanées, le
fournisseur répondait 429. Maintenant les appels font la queue sur un seul
thread, et l'interface récupère les résultats par une file, toutes les 100 ms,
via `after()` — ce qui évite de toucher à Tkinter depuis un autre thread.

---

## Diapo 12 — Le mode hors ligne

**À l'écran**

```python
def repondre_archive(suspect, question):
    q = mots_cles(question)
    for champ, intro in (("sait",   "Puisque vous insistez… "),
                         ("alibi",  "Cette nuit, "),
                         ("secret", "Ça ne regarde personne, mais… ")):
        if len(q & mots_cles(getattr(suspect, champ))) >= 2:
            return intro + getattr(suspect, champ)
    return random.choice(DEFLEXIONS)
```

**À dire**

Le jeu doit rester jouable sans clé API et sans réseau. C'est une contrainte
qu'on s'est imposée, et elle a un effet secondaire utile : elle force
l'architecture à être propre.

Le repli est volontairement simple : on extrait les mots significatifs de la
question (quatre lettres minimum, sans les mots vides), on les compare aux mots
du champ `sait`, puis `alibi`, puis `secret` du suspect. Si deux mots communs,
on renvoie le champ avec une amorce de phrase. Sinon, une déflection au hasard.

Ce n'est pas de l'IA — c'est de la correspondance de mots-clés — mais ça suffit
à jouer, et ça permet de tester tout le reste du jeu sans dépenser un jeton.

---

## Diapo 13 — L'interface

**À l'écran** — la maquette HTML, ou une capture

**À dire**

Direction artistique : **« le procès-verbal »**. L'écran n'est pas une
application, c'est une chemise d'enquête posée sur un bureau. Papier, copie
carbone, fiches cartonnées, machine à écrire, tampon rouge.

Trois décisions :

- **Tous les jetons de design sont dans `theme.py`** — couleurs, polices,
  métriques. `ui.py` ne contient aucun code hexadécimal. On peut changer toute
  la direction artistique en touchant un seul fichier.
- **Chaînes de repli pour les polices.** Archivo Narrow et Courier Prime ne sont
  pas garanties sur Windows : `("Archivo Narrow", "Arial Narrow", "Segoe UI")`
  et `("Courier Prime", "Courier New", "Consolas")`.
- **Dégradation propre des assets.** Les portraits sont optionnels : s'ils
  manquent, la fiche affiche un placeholder hachuré dessiné au Canvas. Le jeu
  tourne avec ou sans.

Contrainte tenue de bout en bout : **bibliothèque standard uniquement**.
Tkinter, `urllib`, `json`, `threading`, `queue`, `dataclasses`. Aucune
dépendance à installer.

---

## Diapo 14 — Ce qui n'est pas fini

**À l'écran** — la liste, honnêtement

- Packaging (`pyproject.toml`, `LICENSE`, dépôt git) — pas commencé
- Assets graphiques — les prompts sont écrits, rien n'est généré
- Écran de chargement animé — aujourd'hui une simple ligne de texte
- Refonte complète de `ui.py` en Canvas unique — la version actuelle est
  fonctionnelle mais pas fidèle à la maquette
- Le mode hors ligne ne contient que 2 affaires — ça se répète vite

**À dire**

Autant le dire clairement : le moteur est fini et testé, l'interface est
fonctionnelle mais pas finie, et la distribution n'est pas commencée.

Le point bloquant restant est un défaut de chemin : `archives.py` et
`palmares.py` étaient ancrés sur le répertoire courant, donc lancés depuis un
autre dossier le jeu ne trouvait plus ses fichiers. C'est corrigé — les deux
sont maintenant ancrés sur `Path(__file__).parent.parent`.

---

## Diapo 15 — Ce qu'on a appris

**À l'écran**

> 1. Ce qu'on peut décider en code, on ne le demande pas au modèle.
> 2. Un modèle de langage n'est pas une base de données : il faut trois filets.
> 3. La latence est un problème de rédaction, pas d'infrastructure.
> 4. Séparer les couches, c'est ce qui rend l'IA testable.

**À dire**

Quatre leçons concrètes, tirées de bugs réels, pas de théorie.

1. **Les axes tirés par graine.** On a perdu du temps à demander au modèle
   d'être original. Il ne l'est pas. On lui impose le décor, il redevient
   intéressant.
2. **La sortie structurée ne suffit pas.** Même avec un schéma strict, une
   réponse peut arriver tronquée. Il faut récupérer, puis valider.
3. **65 secondes d'attente, ça ne se règle pas avec un spinner.** Ça se règle
   en demandant moins de texte.
4. **Le `Protocol` `Fournisseur`.** C'est ce qui permet de tester 70 cas en
   3 ms et de jouer sans réseau. Sans cette séparation, le projet serait
   intestable.

---

## Questions probables du jury

**« Est-ce que l'IA peut tricher et donner le coupable tout de suite ? »**
Le prompt le lui interdit explicitement, et l'historique de conversation la
contraint à la cohérence. En pratique, sur les parties testées, elle ne le fait
pas. Mais ce n'est pas une garantie formelle : c'est une consigne, pas un
mécanisme. C'est une limite honnête du projet.

**« Combien ça coûte par partie ? »**
Environ 5 300 jetons, dont 4 300 pour la génération. Cinq appels : une
génération, trois ou quatre questions, une confrontation.

**« Pourquoi pas un modèle local ? »**
Le projet est en bibliothèque standard uniquement, sans dépendance. Un modèle
local demanderait des gigaoctets de poids et une bibliothèque d'inférence. Le
compromis retenu est : API cloud par défaut, repli hors ligne par mots-clés.

**« Pourquoi Tkinter et pas une interface web ? »**
Contrainte assumée : zéro dépendance, installable partout, testable sans
navigateur. Le coût est une interface moins libre — d'où la maquette HTML qui
sert de cible, et la refonte en Canvas unique qui reste à faire.

**« Comment savez-vous que le coupable se trahit vraiment ? »**
C'est écrit dans le prompt de confrontation, et vérifié sur les parties réelles :
quand le coupable est dans le duo, la scène contient un détail qu'il ne pouvait
pas connaître. Quand il n'y est pas, la contradiction est un simple malentendu
et personne ne se trahit — c'est ce qui rend la confrontation informative.

---

## Chiffres à retenir

| | |
| --- | --- |
| Lignes de code (application) | ~1 600 |
| Lignes de tests | ~590 |
| Tests | 70, en 3 ms, sans réseau |
| Prompts | 3 |
| Suspects par affaire | 4 |
| Génération d'une affaire | 26 s (médiane) |
| Jetons par partie | ~5 300 |
| Dépendances externes | 0 |
