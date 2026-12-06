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

### 3.1 — Le champ de saisie ne gère pas le collage ni les accents composés

`_touche()` n'accepte que `len(evenement.char) == 1`. Conséquences :

- **Ctrl+V ne colle rien.** Le presse-papiers est inaccessible.
- **Les caractères composés sont ignorés.** Sur un clavier français, « é »
  arrive souvent comme une seule touche (donc `char == "é"`, longueur 1) —
  mais un « œ » ou un caractère saisi par composition IME peut arriver en
  plusieurs événements.
- **Pas de flèches, pas de sélection, pas de Home/End.** Le champ est un
  simple accumulateur de caractères.

C'est acceptable pour une question courte, mais c'est le premier point à
reprendre si le jeu doit être confortable. Un `tk.Entry` invisible, positionné
hors écran, donnerait gratuitement le collage, la sélection et l'IME — il
suffirait de dessiner son contenu à la main.

### 3.2 — Le défilement ne suit pas le clavier

`_molette` ne répond qu'à la molette. PageUp/PageDown/Home/End ne font rien.
Peu grave, mais incohérent avec un transcript qu'on peut faire défiler.

### 3.3 — Aucun retour visuel pendant une génération longue

La génération d'une affaire prend 21 à 39 s (mesuré). Pendant ce temps, la
transcription affiche « L'IA invente une affaire… » et le bouton « ENVOYER »
affiche « … ». Il n'y a ni animation, ni progression, ni possibilité
d'annuler. La maquette prévoyait un curseur qui clignote dans la
transcription (§4.3 de `PROMPTS.md`) : ce n'est pas implémenté.

### 3.4 — Le palmarès n'est pas rafraîchi après une partie

`palmares.enregistrer()` écrit le fichier, mais la colonne gauche n'est
redessinée qu'au prochain `_redessiner()`. En pratique le verdict déclenche
bien un redessin, donc le palmarès se met à jour — mais c'est un effet de
bord, pas une intention. À rendre explicite.

### 3.5 — Les icônes et les ambiances ne sont pas utilisées

`assets/icones/` (6 fichiers) et `assets/ambiances/` (6 fichiers) sont
produits par le build mais jamais chargés. `theme.icone()` existe et n'est
appelé nulle part. Soit on les emploie (une vignette d'ambiance dans l'en-tête
de la transcription, une icône par bouton), soit on cesse de les produire.

### 3.6 — `PAPIER_CLAIR` et `SUR_ENCRE` sont inutilisées

Deux constantes de `theme.py` ne sont référencées nulle part. À supprimer ou
à employer.

### 3.7 — Le placeholder de portrait est un dessin de secours, pas un état

`_portrait_absent()` dessine une silhouette hachurée. Elle ne s'affiche que si
`assets/portraits/` est absent — c'est-à-dire jamais en pratique, puisque les
assets sont versionnés. C'est du code mort utile (le jeu doit tourner sans
assets), mais il n'est couvert par aucun test.

### 3.8 — Pas de test de la vue

Les 70 tests couvrent le moteur, les fournisseurs, le LLM, les archives, le
palmarès, les prompts et la config. **Aucun ne touche `ui.py`, `rendu.py` ou
`theme.py`.** Les régressions de mise en page — celles corrigées ci-dessus —
ne sont attrapées que par une capture d'écran manuelle.

Un test de non-régression serait possible sans afficher de fenêtre : créer un
`tk.Tk()` caché, instancier `Application`, appeler `_redessiner()`, et vérifier
que `_zones` contient les cinq zones attendues et que les coordonnées restent
dans le canvas. Cela attraperait un débordement de colonne.

---

## 4. Ce qui tient

Vérifié sur captures, aux trois états :

- **Taille par défaut (1120 × 820)** : quatre fiches avec portrait pleine
  largeur, nom et rôle sur deux lignes, compteur, boutons, aide, palmarès.
  Rien ne se chevauche, rien n'est tronqué.
- **Taille minimale (900 × 660)** : bandeaux photo cadrés sur les yeux, noms
  et rôles lisibles, palmarès et aide toujours visibles.
- **Verdict** : ligne rouge dans le flux, tampon dans sa bande réservée, nom
  du coupable entièrement lisible.
- **Défilement** : calé sur un début de ligne en haut, sur une fin de ligne en
  bas ; la barre n'apparaît que si le contenu déborde.
- **Survol** : curseur main, fond de fiche éclairci, bouton inversé.
- **Sélection** : point rouge, filet rouge, ombre dure, deux fiches au plus.

---

## 5. Ordre de reprise suggéré

1. **Champ de saisie** (§3.1) — le seul défaut qui gêne vraiment le jeu.
2. **Test de la vue** (§3.8) — pour que les corrections ci-dessus ne
   régressent pas.
3. **Retour visuel de génération** (§3.3) — 21 à 39 s sans repère, c'est long.
4. **Nettoyage** (§3.5, §3.6) — icônes et ambiances : les employer ou les
   retirer du build.
