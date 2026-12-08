# ALIBI — audit de la refonte UI/UX

Audit mené après implémentation, sur le code réel et sur des captures de la
fenêtre Tkinter aux trois états (taille par défaut, taille minimale, verdict).
Chaque constat est vérifié, pas supposé : les largeurs de texte sont mesurées
avec `tkinter.font`, les contrastes calculés selon WCAG 2.1.

Maquette de référence : [`maquette/alibi.html`](alibi.html).
Jetons : [`alibi/theme.py`](../alibi/theme.py).

---

## 1. Ce qui a été corrigé pendant l'audit

Ces défauts ont été trouvés en comparant la maquette HTML et la vue Tkinter,
puis corrigés. Ils sont listés parce qu'ils disent où la maquette et le code
divergent — c'est la leçon à retenir pour la suite.

### 1.1 — Le DPI cassait toute la mise en page

**Le défaut le plus grave.** Tk convertit une taille de police en points par
`scaling / 72`. Sur cet écran à 125 %, `tk scaling` vaut 1,6683 : « Arial
Narrow 9 » mesurait 119 px au lieu de 105. Toute la mise en page étant en
pixels (`FICHE_L`, `GOUTTIERE`, `BANDEAU`), chaque libellé était 25 % trop
large et se tronquait.

Symptômes visibles sur la capture : « HÉLÈNE MAUVO… », « CONFRONTATI… »,
« Bibliothécaire en ch… », et le bandeau qui débordait à droite.

**Correctif** : `theme.caler_echelle()` fixe `tk scaling` à 1,3333 (96 DPI)
avant de construire les polices. Le texte garde sa taille en pixels ; il
paraît un peu plus petit sur un écran haute densité, ce qui est le prix
assumé d'une grille en pixels.

`theme.geometrie()` divisait aussi par `scaling / 1.3333`, ce qui rapetissait
la fenêtre de 20 %. Le processus étant DPI-aware, `geometry` et
`winfo_screenwidth` parlent tous deux en pixels physiques : la division est
supprimée.

### 1.2 — La gouttière d'auteur était trop étroite

La maquette tient à 104 px parce qu'Archivo Narrow est étroite. En Tkinter,
Arial Narrow 9 mesure « BERTRAND MALICORNE » à 120 px : **24 des 48 noms de
l'archive étaient tronqués**.

**Correctif** : `GOUTTIERE` passe de 104 à 132 px. La transcription perd
28 px sur 572, et plus aucun nom ne se tronque.

### 1.3 — Les rôles étaient tronqués

« Bibliothécaire en chef du fonds ancien » mesure 176 px pour 146 px utiles.
Un rôle sur trois était coupé.

**Correctif** : le rôle s'enroule sur deux lignes, et le nom remonte d'autant
(bloc ancré par le bas, donc jamais de débordement). `BLOC_TEXTE_FICHE` passe
de 44 à 60 px.

### 1.4 — Le portrait laissait une bande grise

La fiche nominale fait 220 px, le bloc texte 60 : il reste 160 px pour le
portrait. Les variantes préparées étaient 172, 140, 112 et 72 — la vue
retombait sur 140 et laissait 20 px de carton gris sous chaque visage.

**Correctif** : une variante `_plein` à 160 px exactement, et l'étiquette de
papier commence là où finit le portrait.

**Depuis, le portrait a été retiré** : la fiche porte un numéro de dossier.
Ces deux défauts n'ont plus d'objet, et le code qui les corrigeait est parti
avec les images. Voir §3.11.

### 1.5 — À la taille minimale, le portrait coupait le visage

À 900 × 660, une fiche ne fait que 112 px de haut : le portrait n'a plus que
72 px pour 158 de large. Le recadrage par le haut ne montrait que du front.

**Correctif** : un bandeau 158 × 72 cadré sur les yeux (`biais=0.30` au lieu
de 0.12), et le nom passe sous le bandeau sur une étiquette de papier.

### 1.6 — Le tampon de verdict recouvrait le verdict

Posé en surimpression au bas de la feuille, il masquait la ligne de verdict :
« Raté : le coupable était Ga. » — le nom du coupable était illisible.

**Correctif** : le tampon occupe une bande réservée, et la zone de
transcription se réduit d'autant. La maquette HTML fait de même
(`.dossier--fini .verbatim{padding-bottom:150px}`).

### 1.7 — Contrastes sous le seuil

Calculés selon WCAG 2.1, sur les fonds réels :

| Texte | Avant | Après | Fond |
| --- | --- | --- | --- |
| Métadonnées (`MACHINE`) | 3,25:1 | **4,59:1** | copie carbone |
| Verdict (`TAMPON`) | 3,18:1 | **4,54:1** | copie carbone |
| Contour de fiche (`FILET_FORT`) | 2,33:1 | **3,09:1** | copie carbone |
| Graduation éteinte | 1,40:1 | **2,07:1** | papier |

`MACHINE` passe de `#6E6459` à `#564E45`, `TAMPON_FONCE` de `#8C382B` à
`#85382B`, `FILET_FORT` de `#8A7A66` à `#756753`, et une constante
`JAUGE_ETEINTE` (`#9C8E79`) apparaît pour le compteur de questions.

Le rouge `TAMPON` reste à `#AB4837` : il est réservé aux aplats et aux filets,
où le seuil est de 3:1, et c'est la couleur échantillonnée sur le tampon livré.

### 1.8 — Le compteur de questions mentait au-delà de cinq

Cinq traits fixes : à la sixième question, la fiche affichait toujours cinq
traits pleins. Le jeu ne plafonne pas les questions, seulement le score.

**Correctif** : au-delà de cinq, le nombre s'écrit en chiffres.

### 1.9 — Le titre était écrasé en fenêtre étroite (maquette)

Sous 980 px, le bandeau s'enroulait et le titre tombait à « Le S… ».

**Correctif** : le bandeau passe en grille à trois colonnes, les statistiques
descendent sous le titre. Un second palier à 620 px met les fiches en 2 × 2.

---

## 2. Cohérence maquette ↔ code

| Élément | Maquette HTML | Tkinter | Écart |
| --- | --- | --- | --- |
| Papier | `#E1CDB6` | `#E1CDB6` | — |
| Copie carbone | `#C5C2BA` | `#C5C2BA` | — |
| Encre | `#23211E` | `#23211E` | — |
| Carbone | `#2B4A63` | `#2B4A63` | — |
| Tampon | `#AB4837` | `#AB4837` | — |
| Kraft | `#BE9467` | `#BE9467` | — |
| Métadonnées | `#564E45` | `#564E45` | — |
| Colonne gauche | 380 px | 380 px | — |
| Gouttière | 116 px | 132 px | **assumé** : Archivo Narrow ≠ Arial Narrow |
| Fiche | 160 px | 160 px | — |
| Bandeau | 96 px | 96 px | — |
| Titres | Archivo Narrow | Arial Narrow (repli) | **assumé** : police non installée |
| Transcription | Courier Prime | Courier New (repli) | **assumé** : police non installée |

Les deux écarts de police sont des replis, pas des oublis : Archivo Narrow et
Courier Prime ne sont pas installées sur cette machine. `theme.FAMILLES_TITRE`
et `FAMILLES_MONO` les essaient en premier, et `theme._charger_polices_personnalisees()`
charge les `.ttf` de `assets/polices/` s'ils sont livrés un jour.

**Conséquence à retenir** : toute largeur mesurée dans la maquette HTML doit
être re-mesurée en Tkinter. Les deux moteurs de rendu ne donnent pas les mêmes
métriques pour une même famille.

---

## 3. Problèmes techniques restants

Les huit points de la première version de cet audit ont été traités. Ils sont
gardés ici, avec leur correctif, parce qu'ils disent ce qui a été vérifié et
comment.

### 3.1 — Le champ de saisie ne gérait pas le collage ni les accents composés

`_touche()` n'acceptait que `len(evenement.char) == 1` : Ctrl+V ne collait
rien, les caractères composés étaient ignorés, et il n'y avait ni flèches, ni
sélection, ni Home/End.

**Correctif** : un vrai `tk.Entry`, placé hors écran à `(-2000, -2000)`. Il
apporte gratuitement le collage, les flèches, la sélection, Home/End,
l'annulation et l'IME ; le Canvas dessine son contenu à la main
(`_dessiner_champ`), avec le curseur, la sélection surlignée et le défilement
horizontal. Tkinter n'ayant pas de région de découpe, une bande opaque de la
couleur de la feuille recouvre ce qui dépasse du champ.

### 3.2 — Le défilement ne suivait pas le clavier

`_molette` ne répondait qu'à la molette.

**Correctif** : PageUp / PageDown feuillettent d'une page, Ctrl+Home et
Ctrl+End vont au début et à la fin (`_defiler`). Home et End seuls restent au
champ de saisie : les détourner casserait le déplacement du curseur.

### 3.3 — Aucun retour visuel pendant une génération longue

La génération prend 21 à 39 s (mesuré) sans autre repère que « L'IA invente
une affaire… ».

**Correctif** : `_dessiner_attente` affiche le temps écoulé, une horloge et
un point qui avance d'un cran par seconde. Pas de fausse barre de
progression : on ne connaît pas l'avancement réel. Une illustration
d'ambiance occupe la place des fiches pendant ce temps.

### 3.4 — Le palmarès n'était pas rafraîchi après une partie

`palmares.enregistrer()` écrivait le fichier, mais le redessin qui suivait
était un effet de bord du verdict.

**Correctif** : le redessin de `accuser()` est commenté comme intentionnel.
`_dessiner_colonne` relit `palmares.lire()` à chaque dessin, donc le
classement est à jour.

### 3.5 — Les icônes et les ambiances n'étaient pas utilisées

Les six icônes et les six ambiances étaient produites par le build mais
jamais chargées.

**Correctif** : les ambiances servent d'illustration pendant la génération.
Pour les icônes, une seule est employée — l'horloge, devant le temps écoulé.
Les cinq autres ne désignent aucune action de cet écran : les poser serait de
la décoration. Elles restent produites, prêtes pour un écran qui en aurait
l'usage.

Le build avait par ailleurs un défaut : `recadrer_contenu` promettait de
garder « la plus grande tache connexe » mais ne prenait que la boîte
englobante de l'alpha, si bien qu'un fragment de l'icône voisine restait
collé au bord droit de quatre des six fichiers. Le recadrage garde maintenant
la plus grande tache et celles qui la recoupent — une empreinte est faite de
crêtes séparées, une horloge a des aiguilles détachées — et écarte le
fragment voisin.

### 3.6 — `PAPIER_CLAIR` et `SUR_ENCRE` étaient inutilisées

**Correctif** : `PAPIER_CLAIR` est supprimée. `SUR_ENCRE` (`#EFE2D0`) est
employée pour le libellé des boutons survolés : sur l'aplat d'encre, elle fait
12,59:1 là où `PAPIER` n'en faisait que 10,41:1.

### 3.7 — Le placeholder de portrait n'était couvert par aucun test

`_portrait_absent()` dessinait une silhouette hachurée, utilisée seulement si
`assets/portraits/` était absent.

**Correctif** : un test redirigeait `theme.DOSSIER_PORTRAITS` vers un
répertoire vide. **Sans objet depuis §3.11** : la fiche ne charge plus
d'image, donc il n'y a plus de placeholder.

### 3.8 — Aucun test ne touchait la vue

Les 70 tests couvraient le moteur, les fournisseurs, le LLM, les archives, le
palmarès, les prompts et la config — rien sur `ui.py`, `rendu.py` ou
`theme.py`. Les régressions de mise en page n'étaient attrapées que par une
capture manuelle.

**Correctif** : `tests/test_vue.py`, qui ouvre une fenêtre `withdraw` et
vérifie l'échelle DPI, les zones cliquables, la tenue des noms et des rôles,
les contrastes, le numéro de dossier, le champ de saisie, le défilement au
clavier et la bande réservée au tampon. Le test de la gouttière a été vérifié
en réintroduisant `GOUTTIERE = 104` : 24 échecs.

### 3.9 — La graduation éteinte du compteur était invisible

Trouvé en vérifiant les captures après les correctifs ci-dessus. `#9C8E79`
ne faisait que 2,07:1 sur l'étiquette de papier, sous le seuil de 3:1 d'un
élément d'interface (WCAG 1.4.11) : le trait éteint disparaissait, et « 0
question » ne se distinguait pas d'une fiche sans compteur.

**Correctif** : `JAUGE_ETEINTE` passe à `#7E7160` (3,08:1 sur le papier). Le
test de contraste couvre maintenant les deux éléments d'interface, pas
seulement le contour de fiche.

### 3.10 — L'indicateur de génération s'éteignait une seconde sur quatre

Trouvé sur la capture de l'état de génération. Trois points dont `ecoule % 4`
allumait les premiers : à 8 s, aucun n'était allumé. Les points éteints ne
faisaient de plus que 1,8:1 sur la copie.

**Correctif** : un seul point, qui avance d'un cran par seconde sur trois
positions. Il est toujours visible, et il bouge.

---

## 4. Ce qui tient

Vérifié sur captures, aux trois états :

- **Taille par défaut (1120 × 820)** : quatre fiches numérotées, nom et rôle
  sur deux lignes, compteur, boutons, aide, palmarès. Rien ne se chevauche,
  rien n'est tronqué.
- **Taille minimale (900 × 660)** : numéros de dossier en petit, noms et
  rôles lisibles, palmarès et aide toujours visibles.
- **Verdict** : ligne rouge dans le flux, tampon dans sa bande réservée, nom
  du coupable entièrement lisible.
- **Défilement** : calé sur un début de ligne en haut, sur une fin de ligne en
  bas ; la barre n'apparaît que si le contenu déborde.
- **Survol** : curseur main, fond de fiche éclairci, bouton inversé.
- **Sélection** : point rouge, filet rouge, ombre dure, deux fiches au plus.

---

## 5. Ordre de reprise — fait

1. **Champ de saisie** (§3.1) — fait : `tk.Entry` hors écran.
2. **Test de la vue** (§3.8) — fait : `tests/test_vue.py`, 14 tests.
3. **Retour visuel de génération** (§3.3) — fait : temps écoulé, horloge,
   point qui avance, ambiance.
4. **Nettoyage** (§3.5, §3.6) — fait : ambiances employées, horloge employée,
   `PAPIER_CLAIR` supprimée, `SUR_ENCRE` employée, recadrage des icônes
   corrigé.

Deux défauts de plus ont été trouvés en vérifiant les captures après ces
correctifs : la graduation éteinte du compteur (§3.9) et l'indicateur de
génération qui s'éteignait une seconde sur quatre (§3.10). Tous deux sont
corrigés et couverts.

### 3.11 — Le portrait ne correspondait à personne

La fiche portait un portrait. Une affaire générée invente ses noms, qui ne
correspondent à aucun fichier : la vue retombait sur le portrait de même rang.
Quatre inconnus qui se ressemblaient d'une partie à l'autre, et un dossier
`assets/portraits/` de 1,1 Mo pour six variantes par visage.

**Correctif** : le portrait est remplacé par un **numéro de dossier**, dessiné
par `_dessiner_numero` — le chiffre au centre, un filet de cadre autour, comme
la vignette d'un procès-verbal. La police suit la place : 56 pt sur la fiche
nominale, 24 pt à la taille minimale.

Ce que cela retire : les deux régimes de carton (`FICHE_H_DEUX_LIGNES`,
`_fiche_courte`), le placeholder hachuré (`_portrait_absent`), les constantes
`PORTRAITS`, `PORTRAITS_RANG`, `PORTRAIT_L`, `SUFFIXE_BANDEAU`,
`DOSSIER_PORTRAITS`, les trois `PLACEHOLDER*`, les fonctions `theme.portrait`
et `theme.bandeau`, la génération des portraits au build, et le dossier
`assets/portraits/` lui-même.

**Ce qui reste ouvert** : rien de bloquant. Les cinq icônes inemployées
(clé, empreinte, enveloppe, loupe, tampon) attendent un écran qui leur donne
un sens ; les produire ne coûte rien au build.
