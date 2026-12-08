# ALIBI — le code, fichier par fichier

Guide de lecture. Pour chaque fichier : **à quoi il sert**, **ce qu'il contient**,
**les points importants**, et **ce qu'il ne fait pas** (c'est souvent le plus
instructif).

Ordre de lecture conseillé : `modele` → `score` → `prompts` → `fournisseurs` →
`moteur` → `llm` → `config` → `archives` → `executeur` → `ui` → `theme` →
`palmares` → `__main__`.

---

# Vue d'ensemble

```
                        ┌──────────────┐
                        │  __main__.py │  point d'entrée, argparse
                        └──────┬───────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
        ┌──────────┐    ┌────────────┐   ┌──────────┐
        │  ui.py   │───►│ moteur.py  │──►│fournisseurs│
        │ Tkinter  │    │  règles    │   │  .py     │
        └────┬─────┘    └────────────┘   └────┬─────┘
             │                                 │
             ▼                          ┌──────┴──────┐
        ┌──────────┐                    ▼             ▼
        │ theme.py │              ┌─────────┐   ┌──────────┐
        │ palmares │              │ llm.py  │   │archives.py│
        └──────────┘              │  HTTP   │   │ hors ligne│
                                  └────┬────┘   └──────────┘
                                       ▼
                                  ┌─────────┐
                                  │config.py│
                                  └─────────┘

        ┌──────────┐   ┌──────────┐   ┌──────────┐
        │modele.py │   │ score.py │   │prompts.py│
        │ données  │   │  barème  │   │  textes  │
        └──────────┘   └──────────┘   └──────────┘
              (feuilles : personne ne dépend d'elles en retour)
```

**La règle d'or de l'architecture :** les flèches ne remontent jamais. `modele.py`
ne connaît personne. `moteur.py` ne connaît ni Tkinter ni HTTP. `ui.py` ne contient
aucune règle de jeu.

---

# 1. `alibi/__init__.py` — 2 lignes

```python
"""ALIBI — jeu de déduction dont l'IA invente et joue l'affaire."""
__version__ = "1.0.0"
```

Rien d'autre. Il existe pour que `alibi/` soit un **paquet** Python, ce qui permet
`python -m alibi` et `from alibi.moteur import Partie`.

---

# 2. `alibi/config.py` — 55 lignes

**Rôle :** lire la configuration depuis l'environnement et le fichier `.env`.

**Ce qu'il contient**

```python
RACINE = Path(__file__).resolve().parent.parent
FICHIER_ENV = RACINE / ".env"
```

`RACINE` est la **racine du projet**, calculée depuis l'emplacement du fichier —
jamais depuis le répertoire courant. C'est ce qui permet de lancer le jeu depuis
`C:\` sans rien casser.

```python
def _charger_env(chemin=FICHIER_ENV) -> None:
    ...
    if cle and cle not in os.environ:
        os.environ[cle] = valeur
```

Le `.env` est lu **ligne à ligne**, sans bibliothèque externe (pas de
`python-dotenv`). La ligne `if cle not in os.environ` est importante : **une
variable déjà posée dans l'environnement gagne toujours**. Le `.env` est un
défaut, pas une autorité.

```python
@dataclass(frozen=True, slots=True)
class Config:
    cle: str
    url: str
    modele: str
    timeout: int = 180
    essais: int = 3
    mode_json: str = "schema"
```

`frozen=True` = immuable. `slots=True` = pas de `__dict__`, un peu moins de
mémoire et un accès plus rapide.

```python
@property
def utilisable(self) -> bool:
    return bool(self.cle and self.url)
```

C'est **la seule chose** que le reste du code demande à la config : « est-ce
qu'on a une clé ? ». Si non, on bascule sur les archives.

**Ce qu'il ne fait pas :** il ne valide pas la clé, il ne teste pas le réseau. Il
dit seulement si elle est présente.

---

# 3. `alibi/modele.py` — 76 lignes

**Rôle :** les données du domaine. **Le fichier le plus important à comprendre.**

**Trois classes, toutes gelées**

```python
@dataclass(frozen=True, slots=True)
class Suspect:
    nom: str
    role: str
    personnalite: str
    alibi: str
    secret: str
    sait: str
```

| Champ | Signification |
| --- | --- |
| `nom` | le nom du suspect |
| `role` | son métier (« professeure de piano ») |
| `personnalite` | une phrase de caractère |
| `alibi` | **ce qu'il prétend avoir fait cette nuit-là** |
| `secret` | ce qu'il cache — **innocent**, sans rapport avec le crime |
| `sait` | **l'indice matériel qu'il a réellement vu** |

La distinction `secret` / `sait` est le cœur du jeu :
- `secret` = ce qu'il cache **par honte** (cours payés au noir, timbale cassée)
- `sait` = ce qu'il a **vu** et qui peut faire avancer l'enquête

```python
@dataclass(frozen=True, slots=True)
class Affaire:
    titre: str
    lieu: str
    victime: str
    heure: str
    resume: str
    coupable: str
    suspects: tuple[Suspect, ...]
```

`coupable` est une **chaîne** (un nom), pas une référence à un objet `Suspect`.
C'est volontaire : le JSON du modèle contient un nom, et la validation vérifie
que ce nom existe bien parmi les quatre.

```python
@dataclass(frozen=True, slots=True)
class Verdict:
    gagne: bool
    score: int
    secondes: int
    coupable: str
```

**La validation — `depuis_dict`**

```python
@classmethod
def depuis_dict(cls, d: Any) -> "Affaire":
    if not isinstance(d, dict):
        raise AffaireInvalide("affaire : objet attendu")
    simples = {c: _texte(d, c, "affaire") for c in CHAMPS_AFFAIRE}
    brut = d.get("suspects")
    if not isinstance(brut, list) or len(brut) != 4:
        raise AffaireInvalide("affaire.suspects : 4 suspects attendus")
    suspects = tuple(Suspect.depuis_dict(s) for s in brut)
    noms = {s.nom for s in suspects}
    if len(noms) != 4:
        raise AffaireInvalide("noms de suspects non distincts")
    if simples["coupable"] not in noms:
        raise AffaireInvalide("le coupable n'est pas l'un des quatre suspects")
    return cls(suspects=suspects, **simples)
```

Quatre vérifications, dans cet ordre :

1. c'est bien un objet JSON ;
2. chaque champ texte est une **chaîne non vide** (`_texte` fait `.strip()` et
   rejette le vide) ;
3. il y a **exactement 4 suspects** ;
4. les noms sont **distincts** et le **coupable est l'un d'eux**.

**Pourquoi c'est critique :** un LLM peut renvoyer `"coupable": "Hélène"` alors
que le suspect s'appelle `"Hélène Vasseur"`. Sans cette validation, le jeu
planterait au moment de l'accusation, en pleine partie. Ici, on rejette à la
construction et on régénère.

**Ce qu'il ne fait pas :** aucune logique de jeu. Pas de score, pas de tour, pas
de question. Juste des données valides.

---

# 4. `alibi/score.py` — 20 lignes

**Rôle :** le barème. Isolé pour être réglé et testé sans toucher au jeu.

```python
BASE = 1000
COUT_QUESTION = 40
COUT_CONFRONTATION = 100
BONUS_VICTOIRE = 300

def calculer(questions, confrontations, gagne) -> int:
    if questions < 0 or confrontations < 0:
        raise ValueError("compteurs négatifs")
    brut = BASE - COUT_QUESTION * questions - COUT_CONFRONTATION * confrontations
    return max(0, brut + (BONUS_VICTOIRE if gagne else 0))

def potentiel(questions, confrontations) -> int:
    return max(0, BASE + BONUS_VICTOIRE
               - COUT_QUESTION * questions - COUT_CONFRONTATION * confrontations)
```

Deux fonctions, deux usages :

- `calculer` → le score **final**, avec le bonus de victoire ;
- `potentiel` → le score **encore atteignable**, affiché en direct dans le
  bandeau. C'est ce qui crée la tension : le joueur voit son potentiel fondre à
  chaque question.

`potentiel` inclut le bonus de victoire : c'est le plafond, pas le plancher.
Sans lui, le bandeau annonçait « POTENTIEL 860 » et le verdict « score final
1160 » — le joueur dépassait un maximum qu'on venait de lui montrer.

`max(0, ...)` : le score ne descend jamais sous zéro. On peut perdre, pas être
humilié.

**Ce qu'il ne fait pas :** il ne compte rien. Il reçoit des compteurs déjà
calculés par `moteur.py`.

---

# 5. `alibi/prompts.py` — 130 lignes

**Rôle :** les trois textes qui font tourner le jeu. **Le fichier le plus
« créatif ».**

## 5.1 — `SYSTEME_AFFAIRE`

Le prompt qui demande au modèle d'inventer l'affaire. Trois blocs :

**Contraintes de fond**
```
- exactement quatre suspects, noms et rôles français tous différents ;
- le champ "coupable" reprend exactement le "nom" d'un des quatre ;
- chaque suspect a un "secret" innocent, sans rapport avec le crime ;
- chaque "sait" est un indice matériel distinct (objet, heure, bruit, tache) ;
- seul le coupable a un secret lié au crime ;
- aucune violence graphique.
```

**Contraintes de longueur** — c'est ce qui a fait passer la génération de 65 s à
26 s :
```
- "resume" : deux phrases, 45 mots maximum ;
- "personnalite" : une phrase, 15 mots maximum ;
- "alibi" : une phrase, 20 mots maximum ;
- "secret" : une phrase, 20 mots maximum ;
- "sait" : une phrase, 20 mots maximum ;
- "role" : trois à six mots, sans virgule ;
- "titre" : cinq mots maximum ;
```

**Interdiction de bavarder**
```
N'ajoute aucune phrase d'introduction, aucune explication, aucun commentaire.
```

## 5.2 — `AXES` — l'anti-répétition

```python
AXES = {
    "lieu":   ("un port de pêche breton", "un hôtel de luxe à la montagne", ...),
    "epoque": ("les années 1930", "l'immédiat après-guerre", ...),
    "mobile": ("une dette de jeu", "un héritage contesté", ...),
    "forme":  ("un titre de film noir", "un titre énigmatique de deux mots", ...),
}

def _axe(nom: str, graine: int) -> str:
    valeurs = AXES[nom]
    return valeurs[graine % len(valeurs)]
```

**Pourquoi :** sans ça, le modèle retombe toujours sur les mêmes décors
(conservatoire, manoir, librairie) et les mêmes titres. On a eu deux fois « La
Fausse Note » d'affilée.

**Comment :** on ne demande pas au modèle d'être original — il ne sait pas
l'être. On **tire le décor nous-mêmes** avec un modulo sur la graine, et on le
lui impose. C'est le principe : *ce qu'on peut décider en code, on ne le demande
pas au modèle.*

## 5.3 — `SYSTEME_SUSPECT`

Le prompt de jeu de rôle. Il est **formaté** avec les données du suspect :

```python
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
```

Deux consignes de camp, selon que le suspect est le coupable ou non :

```python
CAMP_COUPABLE = ("Tu ES le coupable. Tu mens pour te protéger, tu détournes les soupçons "
                 "vers un autre suspect, mais tu ne t'accuses jamais et tu ne t'effondres pas.")
CAMP_INNOCENT = ("Tu es innocent. Tu dis la vérité sur le crime, mais tu es nerveux et tu "
                 "protèges ton secret.")
```

**Les quatre règles absolues, une par une :**

| Règle | Pourquoi |
| --- | --- |
| « une à trois phrases » | sinon le modèle écrit des paragraphes, la partie traîne |
| « jamais de mention d'IA » | sinon il casse le personnage (« en tant que modèle… ») |
| « ne livre ni ton secret ni ce que tu as vu du premier coup » | **c'est ce qui crée le jeu** : il faut insister |
| « ne contredis jamais une de tes réponses précédentes » | cohérence — appuyée par l'historique |

## 5.4 — `SYSTEME_CONFRONTATION`

```python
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
```

**Le point clé :** `{coupable}` est injecté dans le prompt. Le modèle sait qui
c'est — **le joueur non**. C'est l'information asymétrique du jeu, obtenue en une
ligne de formatage.

## 5.5 — Les constructeurs de messages

```python
def messages_suspect(affaire, suspect, historique, question) -> list[dict]:
    messages = [{"role": "system", "content": systeme_suspect(affaire, suspect)}]
    for q, r in historique[-6:]:
        messages += [{"role": "user", "content": q},
                     {"role": "assistant", "content": r}]
    messages.append({"role": "user", "content": question})
    return messages
```

C'est **la mémoire du personnage**. Trois choses à noter :

1. le message `system` contient tout le personnage (rôle, alibi, secret, camp) ;
2. on rejoue les **6 derniers** échanges — pas tout, pour le coût et parce que le
   modèle perd le fil au-delà ;
3. la question du joueur arrive en dernier, en `user`.

Le format `user` / `assistant` est le format standard des API de chat : le modèle
voit ses propres réponses précédentes comme si c'était lui qui les avait dites.

**Ce qu'il ne fait pas :** aucun appel réseau. Ce fichier ne produit que des
listes de dictionnaires. C'est `llm.py` qui les envoie.

---

# 6. `alibi/llm.py` — 163 lignes

**Rôle :** le client HTTP. **Le fichier le plus « ingénierie ».**

## 6.1 — Le schéma JSON

```python
SCHEMA_AFFAIRE = {
    "type": "object",
    "additionalProperties": False,
    "required": ["titre", "lieu", "victime", "heure", "resume", "coupable", "suspects"],
    "properties": {
        ...
        "suspects": {
            "type": "array", "minItems": 4, "maxItems": 4,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["nom", "role", "personnalite", "alibi", "secret", "sait"],
                ...
            },
        },
    },
}
```

Ce schéma est envoyé au fournisseur dans `response_format`. Le fournisseur
**contraint la génération** à le respecter : le modèle ne peut pas produire une
clé en trop (`additionalProperties: False`) ni un tableau de 3 suspects
(`minItems: 4`).

## 6.2 — `Usage` — le compteur de jetons

```python
@dataclass
class Usage:
    appels: int = 0
    entree: int = 0
    sortie: int = 0

    def ajouter(self, u: dict | None) -> None:
        u = u if isinstance(u, dict) else {}
        self.appels += 1
        self.entree += int(u.get("prompt_tokens", 0) or 0)
        self.sortie += int(u.get("completion_tokens", 0) or 0)
```

Compte les appels et les jetons. Sert à `python -m alibi cout` et au diagnostic.

## 6.3 — Le disjoncteur

```python
class ClientLLM:
    PAUSE = 45.0

    def __init__(self, config, usage=None):
        self._echecs = 0
        self._repos_jusqua = 0.0

    @property
    def disponible(self) -> bool:
        return self.config.utilisable and time.monotonic() >= self._repos_jusqua

    def _ouvrir(self) -> None:
        self._repos_jusqua = time.monotonic() + self.PAUSE
        self._echecs = 0
```

Le fournisseur renvoie des 502 par intermittence. Sans protection, une mauvaise
passe bloque la session entière. Ici : après **3 appels ratés**, le client se met
en pause 45 s, puis redevient utilisable **tout seul**. Pas besoin de relancer le
jeu.

## 6.4 — Les réessais

```python
def _avec_reessais(self, charge: dict) -> str:
    derniere = None
    for essai in range(self.config.essais):
        try:
            texte = self._une_requete(charge)
            self._echecs = 0
            return texte
        except ErreurFatale:
            self._repos_jusqua = float("inf")     # clé morte : inutile d'insister
            raise
        except ErreurLLM as erreur:
            derniere = erreur
            if essai + 1 < self.config.essais:
                base = 4 if "HTTP 50" in str(erreur) else 2
                time.sleep(base ** essai + random.uniform(0, 0.6))
    self._echecs += 1
    if self._echecs >= 3:
        self._ouvrir()
    raise ErreurLLM(f"échec après {self.config.essais} essais : {derniere}")
```

Trois détails importants :

- **`base = 4` sur les 5xx** : le fournisseur sature, il lui faut plus de temps.
  Sur une erreur réseau ordinaire, `base = 2` suffit.
- **`random.uniform(0, 0.6)`** : le *jitter*. Sans lui, plusieurs clients
  retentent exactement au même instant et re-saturent le serveur.
- **`self._echecs += 1` est après la boucle** : le compteur compte les **appels**
  ratés, pas les tentatives. Une génération qui échoue trois fois ne doit pas
  ouvrir le disjoncteur à elle seule.

## 6.5 — La classification des erreurs

```python
except urllib.error.HTTPError as erreur:
    if erreur.code in (400, 401, 403, 404, 422):
        raise ErreurFatale(f"HTTP {erreur.code} : {self._corps(erreur)}") from erreur
    if erreur.code == 429:
        raise ErreurLLM("quota atteint (429)") from erreur
    raise ErreurLLM(f"HTTP {erreur.code}") from erreur
```

| Code | Sens | Traitement |
| --- | --- | --- |
| 400 | requête mal formée | **fatal** — on n'insiste pas |
| 401 / 403 | clé invalide | **fatal** — disjoncteur infini |
| 404 | modèle inconnu | **fatal** |
| 422 | schéma rejeté | **fatal** |
| 429 | quota | récupérable — réessai |
| 5xx | serveur saturé | récupérable — réessai long |

La distinction `ErreurFatale` / `ErreurLLM` est ce qui évite de brûler 3
tentatives sur une clé morte.

**Ce qu'il ne fait pas :** il ne sait pas ce qu'est une affaire. Il envoie des
messages, il reçoit du texte. Point.

---

# 7. `alibi/fournisseurs.py` — 184 lignes

**Rôle :** les deux implémentations du contrat `Fournisseur`. **Le fichier qui
rend le projet testable.**

## 7.1 — Le contrat

```python
class Fournisseur(Protocol):
    nom: str

    def generer_affaire(self, graine: int) -> Affaire: ...
    def repondre(self, affaire, suspect, historique, question) -> str: ...
    def confronter(self, affaire, a, b) -> str: ...
```

`Protocol` = **typage structurel**. Pas besoin d'hériter : il suffit d'avoir ces
trois méthodes. C'est ce qui permet d'avoir deux implémentations totalement
différentes derrière la même interface.

## 7.2 — `extraire_json` — la récupération

C'est le point le plus fragile du projet : un LLM produit du texte, un jeu a
besoin de données. Trois tentatives, de la plus stricte à la plus indulgente.

```python
brut = texte.strip()
if brut.startswith("```"):                       # bloc markdown
    brut = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", brut).strip()

# 1. le texte tel quel
try:
    return json.loads(brut)
except ValueError:
    pass
```

**Tentative 1** : le texte est déjà du JSON propre. C'est le cas normal quand
`response_format` fonctionne.

```python
# 2. premier bloc équilibré
debut = brut.find("{")
profondeur = 0
dans_chaine = False
echappe = False
for i, caractere in enumerate(brut[debut:], start=debut):
    if echappe: ...
    elif caractere == '"': dans_chaine = not dans_chaine
    elif not dans_chaine:
        if caractere == "{": profondeur += 1
        elif caractere == "}":
            profondeur -= 1
            if profondeur == 0:
                try: return json.loads(brut[debut:i + 1])
                except ValueError: break
```

**Tentative 2** : le JSON est noyé dans du texte (« Voici l'affaire : {…} »). On
cherche la première `{`, on compte la profondeur **en ignorant ce qui est entre
guillemets** (sinon une accolade dans une chaîne casse le comptage), et on coupe
au moment où la profondeur revient à zéro.

```python
# 3. réponse tronquée : on referme de force
morceau = brut[debut:]
for tentative in _reparations(morceau):
    try:
        return json.loads(tentative)
    except ValueError:
        continue
```

**Tentative 3** : la réponse est coupée en plein milieu (limite de jetons). On
referme les accolades et les guillemets ouverts, et si ça ne suffit pas on recule
de virgule en virgule pour retirer la dernière paire clé/valeur incomplète.

```python
def _equilibrer(texte: str) -> str:
    """Referme guillemets, accolades et crochets laissés ouverts par une coupure."""
    pile = []
    dans_chaine = False
    echappe = False
    for caractere in texte:
        ...
    if dans_chaine:
        texte += '"'
    fermetures = {"{": "}", "[": "]"}
    return texte + "".join(fermetures[c] for c in reversed(pile))
```

Une **pile** des ouvertures non fermées, puis on les referme dans l'ordre inverse.
Si on est encore dans une chaîne, on ajoute un guillemet.

## 7.3 — `FournisseurCloud`

```python
class FournisseurCloud:
    nom = "cloud"

    def generer_affaire(self, graine: int) -> Affaire:
        derniere = None
        for tentative in range(2):
            texte = self.client.chat(prompts.messages_affaire(graine + tentative),
                                     temperature=0.95, max_tokens=1400,
                                     schema=SCHEMA_AFFAIRE)
            try:
                return Affaire.depuis_dict(extraire_json(texte))
            except AffaireInvalide as erreur:
                derniere = erreur
        raise AffaireInvalide(f"deux générations invalides : {derniere}")
```

Deux tentatives, avec `graine + tentative` : si la première échoue, la seconde
utilise un **autre décor** (les axes changent), donc une chance réelle de
réussir.

Les températures sont réglées par usage :

| Appel | Température | Pourquoi |
| --- | --- | --- |
| génération | **0.95** | on veut de la variété, de l'invention |
| réponse suspect | **0.6** | on veut de la cohérence, pas de la fantaisie |
| confrontation | **0.8** | entre les deux : une scène vivante mais plausible |

## 7.4 — `FournisseurArchive`

```python
class FournisseurArchive:
    nom = "archive"

    def generer_affaire(self, graine: int) -> Affaire:
        return self.hasard.choice(self.affaires)

    def repondre(self, affaire, suspect, historique, question) -> str:
        return repondre_archive(suspect, question)

    def confronter(self, affaire, a, b) -> str:
        coupable = affaire.coupable
        if coupable in (a.nom, b.nom):
            autre = b if coupable == a.nom else a
            return (f"{autre.nom}: Tu disais ne pas être passé par là, pourtant…\n"
                    f"{coupable}: J'ai dit ce que j'avais à dire. Ça ne prouve rien.\n"
                    f"{autre.nom}: Alors pourquoi ta version change dès qu'on gratte ?")
        return (f"{a.nom}: Ce n'est pas ce que j'ai vu.\n"
                f"{b.nom}: Tu m'as mal compris.\n"
                f"{a.nom}: Possible. On était tous les deux fatigués.")
```

Le repli hors ligne. **Ce n'est pas un `if` dans le moteur : c'est un objet.** On
remplace le fournisseur, le moteur ne change pas d'une ligne.

La confrontation d'archive reproduit la même règle que le prompt : si le coupable
est dans le duo, il se trahit ; sinon, c'est un malentendu.

**Ce qu'il ne fait pas :** il ne sait pas si la réponse est bonne. Il produit du
texte, comme le cloud.

---

# 8. `alibi/moteur.py` — 83 lignes

**Rôle :** l'état d'une partie et ses règles. **Aucune dépendance à Tkinter ni au
réseau.**

```python
@dataclass
class Partie:
    affaire: Affaire
    fournisseur: Fournisseur
    questions: int = 0
    confrontations: int = 0
    finie: bool = False
    verdict: Verdict | None = None
    historique: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    debut: float = field(default_factory=time.monotonic)
```

`historique` est un **dictionnaire par nom de suspect** : chaque personnage a sa
propre conversation. C'est ce qui permet à Hélène de se souvenir de ce qu'elle a
dit sans que Gaspard en sache rien.

## 8.1 — `interroger`

```python
def interroger(self, nom: str, question: str) -> str:
    self._verifier()
    question = question.strip()
    if not question:
        raise CoupImpossible("question vide")
    suspect = self.suspect(nom)
    self.questions += 1
    try:
        reponse = self.fournisseur.repondre(
            self.affaire, suspect, self.historique[nom], question)
    except Exception:
        self.questions -= 1          # une panne ne se paie jamais
        raise
    self.historique[nom].append((question, reponse))
    return reponse
```

Trois choses :

1. **on incrémente avant l'appel, on décrémente si ça échoue** — c'est le
   `except` qui remet le compteur. Une panne réseau ne coûte jamais de points.
2. **l'historique n'est mis à jour qu'en cas de succès** — pas de trou dans la
   conversation.
3. **`_verifier()` en premier** — on ne peut pas interroger une partie finie.

## 8.2 — `confronter`

```python
def confronter(self, nom_a: str, nom_b: str) -> str:
    self._verifier()
    if nom_a == nom_b:
        raise CoupImpossible("deux suspects différents sont nécessaires")
    a, b = self.suspect(nom_a), self.suspect(nom_b)
    self.confrontations += 1
    try:
        return self.fournisseur.confronter(self.affaire, a, b)
    except Exception:
        self.confrontations -= 1
        raise
```

Même logique. Note : `self.suspect(nom)` lève `KeyError` si le nom n'existe pas —
c'est une protection contre un nom venu de l'interface.

## 8.3 — `accuser`

```python
def accuser(self, nom: str) -> Verdict:
    self._verifier()
    self.suspect(nom)
    self.finie = True
    gagne = nom == self.affaire.coupable
    self.verdict = Verdict(
        gagne=gagne,
        score=bareme.calculer(self.questions, self.confrontations, gagne),
        secondes=self.secondes,
        coupable=self.affaire.coupable)
    return self.verdict
```

`self.finie = True` **avant** de calculer : la partie est close même si le calcul
échouait. Et `self.suspect(nom)` valide le nom avant de fermer.

**Ce qu'il ne fait pas :** il n'affiche rien, il ne sauvegarde rien, il ne
connaît pas le palmarès. Il rend un `Verdict`, et c'est tout.

---

# 9. `alibi/archives.py` — 86 lignes

**Rôle :** le repli hors ligne — lecture/écriture des affaires et réponses par
mots-clés.

## 9.1 — Les chemins

```python
FICHIER = RACINE / "affaires_demo.json"
```

Ancré sur le paquet, jamais sur le répertoire courant. C'était un bug : lancé
depuis `C:\`, le jeu ne trouvait plus ses fichiers.

## 9.2 — `repondre_archive` — le faux interrogatoire

```python
def repondre_archive(suspect: Suspect, question: str) -> str:
    q = mots_cles(question)
    for champ, intro in (("sait", "Puisque vous insistez… "),
                         ("alibi", "Cette nuit, "),
                         ("secret", "Ça ne regarde personne, mais… ")):
        if len(q & mots_cles(getattr(suspect, champ))) >= 2:
            return intro + getattr(suspect, champ)
    return random.choice(DEFLEXIONS)
```

**Comment ça marche :**

1. on extrait les mots significatifs de la question (4 lettres minimum, sans les
   mots vides comme « dans », « avec », « inspecteur ») ;
2. on les compare aux mots du champ `sait`, puis `alibi`, puis `secret` ;
3. **si deux mots communs**, on renvoie le champ avec une amorce de phrase ;
4. sinon, une déflection au hasard.

**L'ordre est important** : `sait` d'abord (l'indice le plus utile), puis `alibi`,
puis `secret`. C'est une hiérarchie de révélation.

**Ce n'est pas de l'IA** — c'est de la correspondance de mots-clés. Mais ça
suffit à jouer, et ça permet de tester tout le reste sans dépenser un jeton.

## 9.3 — `ecrire_atomique` — l'écriture sûre

```python
def ecrire_atomique(chemin: Path, texte: str) -> None:
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    descripteur, temporaire = tempfile.mkstemp(dir=chemin.parent, suffix=".tmp")
    try:
        with os.fdopen(descripteur, "w", encoding="utf-8") as flux:
            flux.write(texte)
            flux.flush()
            os.fsync(flux.fileno())
        os.replace(temporaire, chemin)
    except BaseException:
        try:
            os.unlink(temporaire)
        except OSError:
            pass
        raise
```

**Pourquoi :** si on écrit directement dans `affaires_demo.json` et que le
processus est tué en plein milieu, le fichier est **tronqué** et toutes les
affaires sont perdues.

**Comment :** on écrit dans un fichier temporaire, on force l'écriture sur le
disque (`fsync`), puis on **remplace** l'original d'un coup (`os.replace`). Sur
Windows comme sur Linux, `replace` est atomique : soit l'ancien fichier, soit le
nouveau, jamais un mélange.

## 9.4 — `charger` / `enregistrer`

```python
def charger(chemin=FICHIER) -> list[Affaire]:
    try:
        brut = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    affaires = []
    for element in brut if isinstance(brut, list) else []:
        try:
            affaires.append(Affaire.depuis_dict(element))
        except AffaireInvalide:
            continue
    return affaires
```

**Une affaire corrompue ne casse pas le chargement** : elle est ignorée, les
autres passent. C'est le comportement d'un fichier édité à la main.

---

# 10. `alibi/executeur.py` — 29 lignes

**Rôle :** un seul thread ouvrier. **Le plus petit fichier, et l'un des plus
importants.**

```python
class Executeur:
    def __init__(self) -> None:
        self._taches = queue.Queue()
        self.resultats = queue.Queue()
        threading.Thread(target=self._boucle, daemon=True).start()

    def soumettre(self, fonction, callback, *args) -> None:
        self._taches.put((fonction, callback, args))

    def _boucle(self) -> None:
        while True:
            fonction, callback, args = self._taches.get()
            try:
                self.resultats.put((callback, True, fonction(*args)))
            except Exception as erreur:
                self.resultats.put((callback, False, erreur))
```

**Le problème résolu :** Tkinter n'est **pas thread-safe**. On ne peut pas
appeler l'API depuis le thread de l'interface (elle gèlerait), ni toucher à
Tkinter depuis un autre thread (ça plante).

**La solution, en deux files :**

```
thread UI  ──put──►  _taches  ──►  thread ouvrier  ──put──►  resultats  ──►  thread UI
   (soumet)                          (exécute)                  (pompe toutes les 100 ms)
```

- `_taches` : les fonctions à exécuter (les appels réseau) ;
- `resultats` : les résultats, avec le callback à appeler et un booléen
  succès/échec.

L'interface appelle `_pomper()` toutes les 100 ms via `after()`, vide la file de
résultats, et exécute les callbacks **dans le thread UI**. C'est là que Tkinter
est touché, et seulement là.

**Pourquoi un seul thread :** la version précédente lançait un thread par appel.
Résultat : rafale de requêtes simultanées, le fournisseur répondait 429. Ici, les
appels font la queue.

`daemon=True` : le thread meurt avec le processus, pas besoin de le fermer.

---

# 11. `alibi/theme.py` — jetons de design

**Rôle :** tous les jetons de design. **`ui.py` ne contient aucun code
hexadécimal.**

## 11.1 — Les couleurs

Échantillonnées sur les assets livrés, pas choisies à l'aveugle : le papier
des textures fait `#E1CDB6`, le carbone `#C5C2BA`, le kraft de la chemise
`#BE9467`, le rouge du tampon `#AB4837`.

```python
PAPIER = "#E1CDB6"
COPIE = "#C5C2BA"
ENCRE = "#23211E"
CARBONE = "#2B4A63"
TAMPON = "#AB4837"          # aplats et filets
TAMPON_FONCE = "#85382B"    # texte du verdict
MACHINE = "#564E45"
KRAFT = "#BE9467"

FILET = "#C0AE97"           # filet fin sur papier
FILET_FORT = "#756753"      # filet fort, contour de fiche
FILET_DOUX = "#BDBAB2"      # filet fin sur copie
MARGE_ROUGE = "#A86252"     # marge rouge de la feuille
JAUGE_ETEINTE = "#9C8E79"   # graduation éteinte du compteur
```

Direction : « le procès-verbal ». Papier, copie carbone, machine à écrire, tampon
rouge. Chaque couleur a un rôle :

| Couleur | Usage |
| --- | --- |
| `PAPIER` | fond général |
| `COPIE` | feuille de transcription, fond des fiches |
| `ENCRE` | texte principal |
| `CARBONE` | **voix du joueur**, potentiel |
| `TAMPON` | **accusation, sélection** — aplats et filets |
| `TAMPON_FONCE` | **texte du verdict** |
| `MACHINE` | métadonnées, libellés |

**Pourquoi deux rouges.** `TAMPON` ne fait que 3,18:1 sur la copie carbone,
sous le seuil de 4,5:1 pour du texte. Il reste donc réservé aux aplats et aux
filets, où le seuil est de 3:1 ; le texte du verdict prend `TAMPON_FONCE`
(4,54:1). Même raison pour `MACHINE`, assombri de `#6E6459` à `#564E45`
(3,25:1 → 4,59:1). Les mesures sont dans `maquette/AUDIT.md`.

## 11.2 — `rendre_dpi_aware`

```python
def rendre_dpi_aware() -> None:
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
```

**Pourquoi :** sur un écran à 125 % ou 150 %, Windows étire la fenêtre et le
texte devient flou. Cette fonction déclare le processus conscient du DPI, **avant
toute création de fenêtre**. Deux tentatives : l'API moderne (Windows 8.1+), puis
l'ancienne.

## 11.3 — Les polices avec repli

```python
FAMILLES_TITRE = ("Archivo Narrow", "Arial Narrow", "Segoe UI", "Helvetica")
FAMILLES_MONO = ("Courier Prime", "Courier New", "Consolas", "Courier")

def choisir(candidats, taille, graisse="normal"):
    famille = next((f for f in candidats if f in disponibles), candidats[-1])
    return (famille, taille, graisse)
```

Archivo Narrow et Courier Prime ne sont pas garanties sur Windows. On prend la
**première disponible** dans la liste, sinon la dernière (toujours présente).

## 11.4 — `caler_echelle` — le piège du DPI

```python
def caler_echelle(racine) -> None:
    try:
        racine.tk.call("tk", "scaling", 1.3333)
    except Exception:
        pass
```

Tk convertit une taille de police en points par `scaling / 72`. Sur un écran à
125 %, `scaling` vaut 1,6683 : « Arial Narrow 9 » mesure 119 px au lieu de
105. Toute la mise en page étant en pixels (`FICHE_L`, `GOUTTIERE`,
`BANDEAU`), chaque libellé était 25 % trop large et se tronquait.

En fixant `scaling` à 1,3333 (96 DPI), les points tombent sur la grille pour
laquelle la vue a été dessinée. Le texte paraît un peu plus petit sur un écran
haute densité — c'est le prix assumé d'une grille en pixels.

**Ce défaut ne se voit pas sur un écran à 100 %.** Il n'a été trouvé qu'en
capturant la fenêtre sur cet écran à 125 %.

## 11.5 — Le numéro de dossier, à la place du portrait

La fiche portait un portrait. Deux problèmes :

- **Une affaire générée invente ses noms**, qui ne correspondent à aucun
  fichier. La vue retombait sur le portrait de même rang : quatre inconnus
  qui se ressemblaient d'une partie à l'autre.
- **Tkinter ne sait pas redimensionner une image.** Le build produisait donc
  cinq hauteurs par portrait (172, 160, 140, 112, 72 px) et un bandeau cadré
  sur les yeux, pour que la vue choisisse la variante qui tient.

Le portrait est remplacé par un **numéro de dossier**, dessiné par
`_dessiner_numero` : le chiffre au centre, un filet de cadre autour, comme la
vignette d'un procès-verbal. La police suit la place disponible — 56 pt sur
la fiche nominale, 24 pt à la taille minimale de fenêtre.

Conséquences : plus d'images à charger, plus de variantes à produire, plus de
placeholder hachuré, et un seul régime de carton au lieu de deux. **Le jeu
tourne sans le dossier `assets/portraits/`**, qui n'est plus livré.

---

# 12. `alibi/ui.py` — la vue Tkinter

**Rôle :** la vue. **Aucune règle de jeu ici : tout passe par `Partie`.**

## 12.1 — Un seul Canvas, pas de widgets natifs

La première version empilait des `Frame`, des `Label`, un `Text` et une
`Listbox`. Le résultat ressemblait à un Tkinter par défaut : gris système,
boutons natifs, coins arrondis. Impossible d'en faire un dossier d'enquête.

Tout est donc dessiné dans **un `Canvas` unique** (`rendu.Toile`). Le prix est
un peu de géométrie ; le gain est une interface qui ressemble vraiment à un
procès-verbal : filets d'un pixel, coins nets, ombre dure, grain de papier.

```python
def _construire(self) -> None:
    self.toile = rendu.Toile(self.racine, width=..., height=...)
    self.toile.pack(fill="both", expand=True)
    self.toile.lier("<Configure>", self._redessiner)
    self.toile.lier("<Button-1>", self._clic)
    self.toile.lier("<Motion>", self._survol)
    self.toile.lier("<MouseWheel>", self._molette)
    self.toile.lier("<Key>", self._touche)
    self.toile.canvas.configure(takefocus=True)
```

Tout redessin part de `_redessiner()`, qui efface le canvas et redessine les
quatre zones dans l'ordre : fond, bandeau, colonne, dossier.

## 12.2 — `rendu.Toile` — les primitives

`rendu.py` ne connaît que des coordonnées et des jetons de `theme.py` :

```python
def rect(self, x1, y1, x2, y2, remplissage=None, contour=None, epaisseur=1)
def filet(self, x1, y1, x2, y2, couleur=None, epaisseur=1)
def texte(self, x, y, contenu, police, couleur=None, ancre="nw", largeur=None)
def ovale(self, x1, y1, x2, y2, remplissage=None, contour=None)
def poser_image(self, x, y, chemin, ...)
```

Plus trois mesures, indispensables parce que Tkinter n'a ni ellipsis ni
retour à la ligne automatique :

```python
def hauteur_texte(self, contenu, police, largeur) -> int   # hauteur enroulée
def largeur_texte(self, contenu, police) -> int            # largeur d'une ligne
def tronquer(self, contenu, police, largeur) -> str        # coupe + « … »
```

**Le cache d'images est obligatoire, pas une optimisation.** Tkinter détruit
une `PhotoImage` dès que plus aucune référence Python ne la tient : sans
`self._images`, les textures, le logo et les tampons disparaîtraient au
premier ramasse-miettes.

## 12.3 — La colonne gauche, dessinée du bas vers le haut

```python
def _dessiner_colonne(self, hauteur: int) -> None:
    bas = hauteur - 14
    # palmarès, puis aide, puis boutons : ancrés en bas, ils gardent leur
    # hauteur naturelle. Les fiches prennent ce qui reste.
    ...
    place = bas - haut_dispo - theme.ECART_FICHE
    hauteur_fiche = max(theme.FICHE_H_MIN, min(theme.FICHE_H, place // 2))
```

C'est l'équivalent du piège de `pack` de la version précédente : si on dessine
les fiches d'abord, elles occupent tout et les boutons sortent de la fenêtre.
En partant du bas, les blocs ancrés gardent leur hauteur et les fiches
s'adaptent.

Les hauteurs ne sont **jamais supposées** : le palmarès est mesuré avec
`hauteur_texte`, et son préfixe avec `largeur_texte`. À 12 px par ligne
supposés, il débordait de la colonne — Courier New 9 fait 17 px.

## 12.4 — La fiche suspect : un numéro et une étiquette

Le carton se partage en deux : le **numéro de dossier** en haut, l'**étiquette
de papier** en bas avec le nom et le rôle. Un seul régime, quelle que soit la
hauteur.

```python
bloc = theme.BLOC_TEXTE_FICHE
haut_etiquette = max(y + 1 + 40, y + hauteur - bloc)
self._dessiner_numero(x, y, numero, largeur, haut_etiquette - y - 1)
self.toile.rect(x + 1, haut_etiquette, x + largeur - 1,
                y + hauteur - 1, theme.PAPIER)
```

Le numéro est centré dans la zone, sur un filet de cadre. Sa police suit la
place : 56 pt sur la fiche nominale, 24 pt à la taille minimale.

Le **rôle est mesuré**, pas supposé : une affaire générée peut en inventer un
de trois lignes. Le bloc est ancré par le bas (`ancre="sw"`), donc il ne
déborde jamais du carton.

Le **compteur de questions** affiche cinq traits jusqu'à cinq, puis le nombre
en chiffres : le jeu ne plafonne pas les questions, seulement le score.

## 12.5 — La transcription, et l'absence de région de découpe

Tkinter n'a **pas de région de découpe**. Impossible de dessiner un texte qui
s'arrête net au bord d'une zone.

La solution : dessiner les lignes **sans limite**, puis peindre deux bandes
opaques de la couleur de la copie carbone par-dessus — l'en-tête et le champ
de saisie. C'est ce qui donne un vrai défilement, sans trou au début de la
feuille.

```python
# --- lignes, dessinées sans limite
self._dessiner_transcription(gauche + 16, zone_haut, droite - 16, zone_bas)
# --- bandes de découpe : en-tête et champ de saisie
self.toile.rect(gauche + 1, haut + 1, droite - 1, zone_haut, theme.COPIE)
self.toile.rect(gauche + 1, zone_bas, droite - 1, bas - 1, theme.COPIE)
```

Le **défilement est calé sur un début de ligne** : en haut de course on saute
des lignes entières, en bas de course on remonte depuis la fin. Sans cela, la
première ligne visible était coupée en deux par la bande de découpe.

## 12.6 — Le flux d'une action

```python
def envoyer(self) -> None:
    if self.occupe or not self.partie or self.partie.finie:
        return
    question = self._champ.strip()
    noms = self._selection(1)
    if not question or not noms:
        return
    self._champ = ""
    nom = noms[0]
    self._dire("Vous", question, "vous")
    self._occupe(True)
    self.executeur.soumettre(
        self.partie.interroger,
        lambda ok, charge: self._reponse_recue(nom, ok, charge),
        nom, question)
```

Le schéma complet :

```
1. vérifier (occupé ? partie finie ?)
2. lire le champ + la sélection
3. vider le champ, afficher la question
4. _occupe(True)  →  le bouton affiche "…", le champ est ignoré
5. soumettre au thread ouvrier
   ...
6. _pomper() reçoit le résultat  →  _occupe(False)  →  callback
7. _reponse_recue affiche la réponse, note la question sur la fiche
```

**Point important :** `self.partie.interroger` est passé **comme fonction**, pas
appelé. C'est le thread ouvrier qui l'appelle. Si on écrivait
`self.partie.interroger(nom, question)`, l'appel se ferait dans le thread UI et
gèlerait la fenêtre.

## 12.7 — `accuser`

```python
def accuser(self) -> None:
    ...
    verdict = self.partie.accuser(nom)
    palmares.enregistrer(verdict, self.partie.affaire.titre)
    self._dire("Verdict",
               ("Affaire résolue. " if verdict.gagne
                else f"Raté : le coupable était {verdict.coupable}. ")
               + f"Score final {verdict.score} en {verdict.secondes}s.", "verdict")
```

L'accusation est **synchrone** : pas d'appel réseau, donc pas besoin du thread
ouvrier. Le verdict s'affiche immédiatement, en rouge tampon.

Le **tampon** occupe une bande réservée au bas de la feuille : posé en
surimpression, il recouvrait la ligne de verdict et le nom du coupable était
illisible.

**Ce qu'il ne fait pas :** aucune règle. Il ne calcule pas le score, il ne
décide pas qui est coupable. Il appelle `Partie` et affiche le résultat.

## 12.8 — Le champ de saisie, et sa limite

Le champ n'est pas un widget : c'est une chaîne (`self._champ`) dessinée à la
main, alimentée par `_touche()`.

```python
def _touche(self, evenement) -> None:
    if evenement.keysym == "Return":
        self.envoyer()
    elif evenement.keysym == "BackSpace":
        self._champ = self._champ[:-1]
    elif evenement.keysym == "Escape":
        self.selection.clear()
    elif len(evenement.char) == 1 and evenement.char.isprintable():
        self._champ += evenement.char
```

**Sa limite :** pas de collage (Ctrl+V), pas de flèches, pas de sélection, pas
d'IME. C'est le premier point à reprendre pour le confort de jeu — voir
`maquette/AUDIT.md` §3.1.

---

# 13. `alibi/palmares.py` — 52 lignes

**Rôle :** les dix meilleures parties, persistées dans `palmares.json`.

```python
FICHIER = RACINE / "palmares.json"
TAILLE = 10
CHAMPS = ("score", "gagne", "secondes", "titre", "date")
```

## 13.1 — La validation

```python
def _valide(entree: object) -> bool:
    """Un fichier édité à la main ne doit pas faire planter le tri."""
    if not isinstance(entree, dict) or not all(c in entree for c in CHAMPS):
        return False
    return (isinstance(entree["score"], int) and not isinstance(entree["score"], bool)
            and isinstance(entree["secondes"], int) and not isinstance(entree["secondes"], bool)
            and isinstance(entree["gagne"], bool)
            and isinstance(entree["titre"], str)
            and isinstance(entree["date"], str))
```

**Le piège `bool` :** en Python, `True` est un `int` (`isinstance(True, int)` est
`True`). Sans le `not isinstance(..., bool)`, un `"score": true` passerait la
validation et ferait planter le tri.

## 13.2 — Le tri

```python
propres.sort(key=lambda e: (-e["score"], e["secondes"]))
return propres[:TAILLE]
```

Tri par **score décroissant**, puis par **durée croissante** : à score égal, la
partie la plus rapide gagne. Puis troncature à 10.

## 13.3 — L'écriture

```python
def enregistrer(verdict, titre, chemin=FICHIER) -> list[dict]:
    entrees = lire(chemin)
    entrees.append({...})
    entrees.sort(key=lambda e: (-e["score"], e["secondes"]))
    entrees = entrees[:TAILLE]
    try:
        ecrire_atomique(chemin, json.dumps(entrees, ensure_ascii=False, indent=1))
    except OSError:
        pass
    return entrees
```

`except OSError: pass` : si le disque est plein ou en lecture seule, **le jeu ne
plante pas**. Le palmarès est un confort, pas une fonction critique.

---

# 14. `alibi/__main__.py` — 100 lignes

**Rôle :** le point d'entrée. `python -m alibi [jouer|archives|generer|test|cout]`.

## 14.1 — Le choix du fournisseur

```python
def _fournisseur(config, forcer_archive, graine=None):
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
```

Trois cas :

1. `archives` demandé explicitement → archive ;
2. clé présente → cloud ;
3. pas de clé mais des archives → archive, avec un message sur `stderr`.

## 14.2 — La fabrique avec secours

```python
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
```

**Le filet de sécurité :** si la génération cloud échoue (réseau, JSON
invalide), on bascule sur une affaire d'archive **sans interrompre la partie**.
Le joueur voit un message, mais il joue.

C'est une **closure** : `fabriquer` capture `fournisseur` et `graine`. L'interface
reçoit une fonction sans argument, et l'appelle quand elle veut une affaire.

## 14.3 — Les commandes

```python
if options.commande == "test":
    import unittest
    suite = unittest.defaultTestLoader.discover("tests")
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
```

`python -m alibi test` lance les 70 tests. Pas besoin de `pytest`.

```python
if options.commande == "cout":
    print(f"Modèle {config.modele} — une partie ≈ 5 appels, "
          f"≈ 5 300 jetons au total (dont ~4 300 pour la génération).\n"
          f"Génération mesurée : médiane 26 s, min 21 s, max 39 s.")
```

`cout` affiche des chiffres **mesurés**, pas estimés.

---

# 15. Les tests — 7 fichiers, 70 tests, 0,06 s

**Rôle :** prouver que le moteur marche sans réseau et sans fenêtre.

| Fichier | Ce qu'il teste |
| --- | --- |
| `test_moteur.py` | 12 tests : interrogatoire, confrontation, accusation, compteurs, pannes |
| `test_archives.py` | 13 tests : chargement, fichier absent, JSON corrompu, écriture atomique |
| `test_palmares.py` | 10 tests : tri, troncature, entrées corrompues |
| `test_config.py` | 9 tests : lecture du `.env`, priorité de l'environnement |
| `test_fournisseurs.py` | 9 tests : `extraire_json` — JSON noyé, tronqué, markdown |
| `test_llm.py` | 9 tests : disjoncteur, réessais, classification des erreurs |
| `test_prompts.py` | 8 tests : variété par graine, formatage sans `KeyError` |

**Le point clé :** `test_llm.py` remplace `_une_requete` par un mock. Aucun test
ne touche le réseau. C'est possible **parce que** `moteur.py` ne connaît pas
HTTP : on lui donne un faux fournisseur.

```python
"""Tests du client : disjoncteur, réessais, classification des erreurs.
Aucun réseau : `_une_requete` est remplacé."""
```

---

# Les cinq décisions qui expliquent tout le code

## 1. Le `Protocol` `Fournisseur`

```python
class Fournisseur(Protocol):
    def generer_affaire(self, graine: int) -> Affaire: ...
    def repondre(self, affaire, suspect, historique, question) -> str: ...
    def confronter(self, affaire, a, b) -> str: ...
```

**Ce que ça permet :** deux implémentations (cloud, archive) derrière la même
interface. Le moteur ne sait pas laquelle il utilise.

**Ce que ça évite :** un `if config.cle:` éparpillé dans tout le code.

## 2. Le moteur ignore Tkinter et HTTP

`moteur.py` reçoit un `Fournisseur` et rend des résultats. C'est ce qui rend
**70 tests en 3 ms** possibles.

## 3. L'information asymétrique

Le prompt de confrontation reçoit `{coupable}`. Le joueur non. C'est **une ligne
de formatage** qui crée tout le jeu.

## 4. Ce qu'on peut décider en code, on ne le demande pas au modèle

Les axes (`AXES`) sont tirés par graine. Les longueurs sont imposées. Le schéma
JSON est contraint. Le modèle ne décide que de ce qu'il fait mieux que le code :
écrire du texte crédible.

## 5. Trois filets sur le JSON

`response_format` → `extraire_json` → `Affaire.depuis_dict`. Chaque couche est
indépendante et attrape un type d'échec différent.

---

# 16. Chneya el « AI » f hadha kol — b technique bsiT

## 16.1 — El 7a9i9a el 3arya

**Ma kaynch AI f el code mte3na.** El code mte3na **ma yefhemch el klem**.

El AI mawjouda f **blassa wa7da barka**: f el serveur mte3 el fournisseur
(`api.zaino-ai.com`). Hna 3andna **client** — programme li yekteb texte w
ysiftou, w yestanna texte.

```
   el code mte3na (Python)              el serveur (el AI)
   ───────────────────────              ──────────────────
   yjme3 el klem  ──── HTTP POST ────►  yefhem el klem
                                         yekteb jomla jdida
   yestanna       ◄─── HTTP 200 ─────   yrajja3 texte
   y7awwel el texte l objet
```

Ya3ni: **el AI machi 7aja mrakkba f el projet.** Hiye service 3al Internet,
kima el météo wala el traduction. Nta tsift so2al, tjaweb.

## 16.2 — Chneya ysir f el serveur (b simple)

El modèle 3andou **milyarat men el paramètres** (ar9am). Kif yekhou el texte
mte3ek, y7awlou l ar9am, w y7seb: **chneya el kelma elli bech tji ba3d hadhi ?**

```
"Le concierge a été retrouvé"  →  [0.23, -1.4, 0.88, ...]  →  "mort"
```

W y3awed hadha **kelma b kelma**, 7atta ykammel. Kol kelma jdida, y3awed
y7seb men jdid. 3liha el génération tekhou 26 seconde: machi 7aja wa7da kbira,
**b el 3adad**.

W 3liha zeda **ma kaynch « 7a9i9a » f el modèle**. Houwa ma y3arfch ila Hélène
9atla wala la. Houwa **yekteb 7aja tchbah l 7aja tchbah l 9issa bolissiya**,
3la khater 9ra bezzef menha.

**Hna el 7aja el mohimma:** el « coupable » machi 7a9i9a f el modèle. **El code
mte3na houwa elli 9arrar** chkoun el coupable, kif jab el JSON w 9ra el champ
`coupable`. Men ba3d, el code mte3na **y9ol l el modèle** « nta Hélène, w nta el
coupable » — w el modèle yel3ab el rôle.

## 16.3 — El 3amaleya kemla: men el prompt 7atta el réponse

Nekhdhou **so2al wa7ed** w netbe3ouh men el loula l el ekhir. El joueur kteb:

> « Où étiez-vous à minuit ? »

### Étape 1 — `ui.py` : el joueur yclicki

```python
def envoyer(self) -> None:
    question = self.champ.get().strip()          # "Où étiez-vous à minuit ?"
    noms = self._selection(1)                    # ["Hélène Vasseur"]
    self._dire("Vous", question, "vous")         # yektebha f el transcription
    self._occupe(True)                           # y9affel el boutons
    self.executeur.soumettre(
        self.partie.interroger,                  # ← fonction, machi appel
        lambda ok, charge: self._reponse_recue(nom, ok, charge),
        nom, question)
```

**Mohim:** `self.partie.interroger` mch m3aytla — **m3addya k fonction**. El
thread ouvrier houwa elli bech y3ayetlha. Ila 3aytna 3liha hna, el fenêtre
tjemmed 26 seconde.

### Étape 2 — `executeur.py` : el thread ouvrier

```python
def _boucle(self) -> None:
    while True:
        fonction, callback, args = self._taches.get()   # yestanna
        try:
            self.resultats.put((callback, True, fonction(*args)))
        except Exception as erreur:
            self.resultats.put((callback, False, erreur))
```

Yekhou el tache men el file, y3ayet 3la `Partie.interroger(nom, question)`.
**Hna el réseau bech yji.** El thread UI yabqa 7orr.

### Étape 3 — `moteur.py` : el règles

```python
def interroger(self, nom: str, question: str) -> str:
    self._verifier()                             # partie finie ?
    question = question.strip()
    if not question:
        raise CoupImpossible("question vide")
    suspect = self.suspect(nom)                  # Hélène
    self.questions += 1                          # +40 points de coût
    try:
        reponse = self.fournisseur.repondre(
            self.affaire, suspect, self.historique[nom], question)
    except Exception:
        self.questions -= 1                      # panne = gratuit
        raise
    self.historique[nom].append((question, reponse))
    return reponse
```

Yzid el compteur, yekhou **el historique mte3 Hélène barka**, w y3ayet 3la el
fournisseur.

### Étape 4 — `fournisseurs.py` : el choix du fournisseur

```python
def repondre(self, affaire, suspect, historique, question) -> str:
    return self.client.chat(
        prompts.messages_suspect(affaire, suspect, historique, question),
        temperature=0.6, max_tokens=220).strip()
```

Yebni el messages (étape 5) w ysifthom l el client HTTP.

### Étape 5 — `prompts.py` : el texte elli bech yemschi

```python
def messages_suspect(affaire, suspect, historique, question):
    messages = [{"role": "system", "content": systeme_suspect(affaire, suspect)}]
    for q, r in historique[-6:]:
        messages += [{"role": "user", "content": q},
                     {"role": "assistant", "content": r}]
    messages.append({"role": "user", "content": question})
    return messages
```

**Hna yetkawwen el prompt el 7a9i9i.** El résultat, b el texte kamel:

```json
[
  {
    "role": "system",
    "content": "Tu incarnes Hélène Vasseur, professeure de piano, dans une affaire
                criminelle. Un détective t'interroge.

                L'affaire telle que tout le monde la connaît : Monsieur Ferrand est
                retrouvé sans vie au pied de l'escalier de service...

                Ta personnalité : Précise, sèche, obsédée par les horaires.

                Ton alibi : Elle affirme être restée dans la salle 12 à répéter
                jusqu'à une heure du matin.

                Ce que tu caches, et que tu n'avoueras qu'en insistant beaucoup :
                Elle donnait des cours particuliers payés en liquide.

                Ce que tu as réellement vu cette nuit-là : Elle a vu la clé de la
                salle 12 posée sur le rebord de la fenêtre du couloir.

                Tu ES le coupable. Tu mens pour te protéger, tu détournes les
                soupçons vers un autre suspect, mais tu ne t'accuses jamais.

                Règles absolues :
                - français, première personne, une à trois phrases ;
                - reste dans la peau du personnage ;
                - ne livre ni ton secret ni ce que tu as vu du premier coup ;
                - ne contredis jamais une de tes réponses précédentes."
  },
  {
    "role": "user",
    "content": "Où étiez-vous à minuit ?"
  }
]
```

**Hadha el prompt.** Machi 7aja s7riya — **texte 3adi**, JSON fih zouz champs.

### Étape 6 — `llm.py` : el HTTP

```python
charge = {"model": self.config.modele, "messages": messages,
          "temperature": temperature, "max_tokens": max_tokens}

requete = urllib.request.Request(
    f"{self.config.url}/chat/completions",
    data=json.dumps(charge).encode("utf-8"),
    headers={"Content-Type": "application/json",
             "Authorization": f"Bearer {self.config.cle}"})

with urllib.request.urlopen(requete, timeout=self.config.timeout) as reponse:
    donnees = json.loads(reponse.read())

return donnees["choices"][0]["message"]["content"]
```

El requête el 7a9i9iya elli temchi 3al Internet:

```http
POST https://api.zaino-ai.com/v1/chat/completions
Content-Type: application/json
Authorization: Bearer sk-...

{
  "model": "claude-smart",
  "messages": [ ...el tableau mte3 étape 5... ],
  "temperature": 0.6,
  "max_tokens": 220
}
```

W el réponse:

```json
{
  "choices": [
    { "message": { "content": "Dans la salle 12. Je répétais. Jusqu'à une heure du matin." } }
  ],
  "usage": { "prompt_tokens": 412, "completion_tokens": 24 }
}
```

El code yekhou **barkat** `choices[0].message.content` — el texte. El ba9i
(`usage`) yemchi l el compteur.

### Étape 7 — el rja3a: `ui.py` yaffichi

```python
def _pomper(self) -> None:
    try:
        while True:
            callback, reussi, charge = self.executeur.resultats.get_nowait()
            self._occupe(False)
            callback(reussi, charge)
    except queue.Empty:
        pass
    self.racine.after(100, self._pomper)
```

Kol 100 ms, el thread UI ychouf el file. Kif yel9a résultat:

```python
def _reponse_recue(self, nom, reussi, charge) -> None:
    self._dire(nom, charge, "suspect")           # "HÉLÈNE" + el réponse
    for fiche in self.fiches:
        if fiche.suspect.nom == nom:
            fiche.noter_question()               # barre f el compteur
    self._maj_info()                             # potentiel -40
```

## 16.4 — El 3amaleya kamla f chkla wa7da

```
 1. JOUEUR kteb "Où étiez-vous à minuit ?" w clicka ENVOYER
        │
 2. ui.py          yekteb el so2al f el transcription, y9affel el boutons
        │
 3. executeur.py   yekhou el tache men el file (thread ouvrier)
        │
 4. moteur.py      questions += 1, yekhou historique["Hélène"]
        │
 5. fournisseurs   yebni el messages
        │
 6. prompts.py     system (personnage kamel) + 6 échanges + so2al
        │
 7. llm.py         HTTP POST  ──────────────────────────────►  SERVEUR
        │                                                         │
        │                                                    el modèle
        │                                                    y7seb kelma
        │                                                    b kelma
        │                                                         │
        │◄──────────────  HTTP 200  {"content": "..."}  ──────────┘
        │
 8. moteur.py      historique["Hélène"].append((so2al, réponse))
        │
 9. executeur.py   y7ott el résultat f el file
        │
10. ui.py          _pomper() kol 100 ms → _reponse_recue()
        │
11. JOUEUR ychouf:  HÉLÈNE
                    Dans la salle 12. Je répétais. Jusqu'à une heure du matin.
```

**El wa9t el kamel:** ~2–4 seconde. Menhom ~0,1 s f el code mte3na, w el ba9i
**el serveur yekteb**.

## 16.5 — Chneya el « prompt » bedhabt

El prompt **mch 7aja spéciale**. Houwa **texte 3adi** f JSON. El structure
`role` / `content` hiya el convention mte3 les API de chat:

| `role` | Chkoun yekteb | Exemple |
| --- | --- | --- |
| `system` | **el code mte3na** | « Tu incarnes Hélène, tu es le coupable… » |
| `user` | **el joueur** | « Où étiez-vous à minuit ? » |
| `assistant` | **el modèle** (el réponses 9bal) | « Dans la salle 12. » |

`system` = el consignes. `user` = el so2al. `assistant` = chneya 9al 9bal.

**3lech n3awdou nzidou el réponses 9bal f kol appel ?** 3la khater el serveur
**sans état** — ma y3arfch chkoun nta, ma y3arfch chneya 9al 9bal. Kol appel
houwa **bdeya jdida**. 3liha n3awdou nsifthoulou el 7iwar kamel (wala 6
échanges) f kol marra.

Hadha 3lech `historique[-6:]` mohim: **houwa el mémoire mte3 el personnage**.
Bla bih, Hélène tansa chneya 9alet f el so2al elli 9ablou.

## 16.6 — El « temperature » — chneya hiya

```python
temperature=0.95   # génération
temperature=0.6    # réponse suspect
temperature=0.8    # confrontation
```

`temperature` = **9addech el modèle ykoun « jary » f el ikhtiyar**.

- **0.0** → yekhtar **dima** el kelma el plus probable. Prédictible, répétitif.
- **0.6** → mazel cohérent, chwaya variété. **Mzyen l el personnage** — lazmou
  yabqa nafs el chakhs.
- **0.95** → yekhtar kelmat moins probables. **Mzyen l el invention** — lazmou
  yjib décor jdid.

Hadha 3lech el génération 0.95 w el réponse 0.6: **el génération lazmha tkoun
originale, el personnage lazmou yabqa cohérent.**

## 16.7 — El « max_tokens » — 3lech kayen

```python
max_tokens=1400   # génération (affaire kamla)
max_tokens=220    # réponse suspect (1-3 jomal)
max_tokens=400    # confrontation (4-6 répliques)
```

`max_tokens` = **el 7add el a9sa men el kelmat** elli el modèle ynajjem yekteb.

Ila ma 7attinehch, el modèle ynajjem yekteb 2000 kelma 3la so2al bsiT. Ila
7attineh 9alil bezzef, el réponse tet9atta3 f el nos (w hna yji `extraire_json`
bech ynajjem).

**El 7aja el mohimma:** `max_tokens` **ma y9ayyedch** el modèle — houwa 7add
barka. El modèle ynajjem ywa9ef 9bal. 3liha el génération 3andha **deux
tentatives** f `FournisseurCloud`.

## 16.8 — El « response_format » — kifech n7asslou 3la JSON

```python
if self.config.mode_json == "schema":
    return {"type": "json_schema",
            "json_schema": {"name": "affaire", "strict": True, "schema": schema}}
```

Hna el 7aja el 9wiya: **ma n9olouch l el modèle « jib JSON » w nstannaw**. Nsifthoulou
**el schéma kamel**, w el fournisseur **y9ayyed el génération** bech t7tarmou.

Ya3ni: el modèle **ma ynajjemch** yekteb `"coupable": 42` wala yensa champ. El
serveur y9ayyed el sortie kelma b kelma.

**3lech `object` ma yekhdemch:** `{"type": "json_object"}` y9ol « jib JSON »
barka — bla schéma. El modèle yjib JSON ama b champs na9sin wala zaidin. W
`aucun` (bla `response_format`) yjib réponses tronquées. **`schema` barka houwa
elli yekhdem** — w hadha mektoub f el README.

## 16.9 — El kholasa: chneya « AI » f el projet

| El 7aja | Chkoun ydirha |
| --- | --- |
| y9arrar chkoun el coupable | **el code mte3na** (y9ra el champ `coupable`) |
| y7seb el score | **el code mte3na** (`score.py`) |
| y9arrar chkoun yel3ab | **el code mte3na** (`moteur.py`) |
| y7affedh el 7iwar | **el code mte3na** (`historique`) |
| **yekteb el affaire** | **el modèle** |
| **yel3ab el personnage** | **el modèle** |
| **yekteb el scène** | **el modèle** |

**El AI hiya barka el « kateb ».** El ba9i kolou code 3adi.

W hadha 3lech el projet ynajjem yekhdem **bla AI** (mode archive): nbeddlou el
kateb b wa7ed li y9ra men fichier. El jeu ma yetbeddelch.

---

# Ce qu'il ne faut pas faire (extrait du PLAN.md)

- **Ne pas ajouter de dépendance externe.** La contrainte « bibliothèque
  standard uniquement » est ce qui rend le projet installable partout et testable
  sans réseau.
- **Ne pas mettre la logique de jeu dans `ui.py`.** Le moteur est testable parce
  qu'il ignore Tkinter. Toute règle ajoutée dans la vue casse cette propriété.
- **Ne pas committer `.env`.** Il est dans `.gitignore`, mais la clé a circulé en
  clair : la régénérer avant toute publication.
