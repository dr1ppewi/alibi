# ALIBI — Direction artistique & prompts d'assets

Document de travail pour la refonte UI/UX de l'interface Tkinter (`alibi/ui.py`).
Maquette de référence : [`maquette/alibi.html`](../maquette/alibi.html).

---

## 1. Le parti pris

L'interface actuelle est un Tkinter par défaut : gris système, boutons natifs, une
`Listbox` pour les suspects, un `ScrolledText` blanc. Le jeu, lui, raconte autre chose :
un procès-verbal, une machine à écrire, des fiches cartonnées, un tampon rouge.

**Direction : « Le procès-verbal ».** L'écran n'est pas une application, c'est une
chemise d'enquête posée sur un bureau. Le joueur n'est pas un utilisateur, c'est
l'inspecteur qui annote un dossier.

Ce que ça change concrètement :

| Aujourd'hui | Demain |
| --- | --- |
| `Listbox` de noms | 4 fiches cartonnées avec photo, rôle, compteur de questions |
| Barre de statut texte | Bandeau d'en-tête : n° de PV, titre d'affaire, potentiel, chrono |
| `ScrolledText` blanc | Feuille de transcription, texte machine à écrire, colonne d'auteur |
| Boutons natifs | Boutons à filet double, « Accuser » tamponné en rouge |
| `messagebox` | Verdict imprimé dans le flux, en rouge tampon |

**Règle d'or :** un seul élément mémorable — la fiche suspect avec sa photo
photocopiée. Tout le reste reste calme, en filets fins, sans ombre ni arrondi.

---

## 2. Jetons de design

### Couleurs

Échantillonnées sur les assets livrés, pas choisies à l'aveugle. Les valeurs
ci-dessous sont celles de `alibi/theme.py`, la source de vérité.

| Nom | Hex | Usage |
| --- | --- | --- |
| `papier` | `#E1CDB6` | Fond général, grain de papier |
| `papier_clair` | `#EFE2D0` | Papier sous lumière |
| `copie` | `#C5C2BA` | Feuille de transcription, fond des fiches |
| `copie_clair` | `#D2CFC8` | Fiche survolée |
| `encre` | `#23211E` | Texte principal, filets forts |
| `carbone` | `#2B4A63` | Voix du joueur, potentiel, compteurs actifs |
| `tampon` | `#AB4837` | Aplats et filets du tampon, sélection active |
| `tampon_fonce` | `#85382B` | Texte du verdict (4,54:1 sur la copie) |
| `machine` | `#564E45` | Métadonnées, libellés, texte secondaire |
| `kraft` | `#BE9467` | Chemise — bandeau d'en-tête |
| `filet` | `#C0AE97` | Filet fin sur papier |
| `filet_fort` | `#756753` | Filet fort, contour de fiche (3,09:1) |
| `filet_doux` | `#BDBAB2` | Filet fin sur copie carbone |
| `marge_rouge` | `#A86252` | Marge rouge de la feuille |
| `jauge_eteinte` | `#9C8E79` | Graduation éteinte du compteur |

Aucun dégradé, aucune ombre douce. Une seule ombre dure : `3px 3px 0` sous la fiche
sélectionnée, comme un carton qui se soulève.

**Contrastes.** Tous les textes atteignent 4,5:1 sur leur fond réel, et les
contours de contrôle 3:1 (WCAG 1.4.11). Le rouge `tampon` ne fait que 3,18:1
sur la copie carbone : il reste réservé aux aplats, et le texte du verdict
prend `tampon_fonce`. Détail des mesures dans [`AUDIT.md`](AUDIT.md).

### Typographie

| Rôle | Police | Réglage |
| --- | --- | --- |
| Titres, libellés, boutons | **Archivo Narrow** (ou `Arial Narrow`) | 600, interlettrage `.10–.16em`, capitales pour les libellés courts |
| Transcription, chiffres, n° de PV | **Courier Prime** (ou `Courier New`) | 13,5 px / 1,68, chiffres tabulaires |
| Corps de texte long | Courier Prime | 13,5 px, largeur max 72 caractères |

Pas de troisième police. Pas d'italique décoratif : l'italique est réservé aux
didascalies de scène.

### Grille

```
┌──────────────────────────────────────────────────────────────┐
│ ALIBI │ PV N° 0042 │ Le piano du troisième…  │ POTENTIEL …   │
├──────────────────────────────┬───────────────────────────────┤
│ FICHES          4 SUSPECTS   │ TRANSCRIPTION      M. FERRAND │
│ ┌────┐ ┌────┐                │  SYSTÈME  L'IA invente…       │
│ │ 01 │ │ 02 │                │  VOUS     Pourquoi la clé…    │
│ └────┘ └────┘                │  HÉLÈNE   Je ne sais pas…     │
│ ┌────┐ ┌────┐                │                               │
│ │ 03 │ │ 04 │                │                               │
│ └────┘ └────┘                ├───────────────────────────────┤
│ [CONFRONTER]                 │ > Pose ta question…  [ENVOYER]│
│ [ACCUSER]                    │                               │
│ [NOUVELLE AFFAIRE]           │                               │
│ aide · palmarès              │                               │
└──────────────────────────────┴───────────────────────────────┘
```

Colonne gauche fixe **380 px** (2 × 160 + 8 + 2 × 26), dossier extensible.
Gouttière d'auteur **132 px** en Tkinter, 116 px dans la maquette HTML — la
différence vient de la police : Archivo Narrow est plus étroite qu'Arial
Narrow, et « BERTRAND MALICORNE » mesure 120 px en Tkinter.

Fenêtre minimale 900 × 660. En dessous de 980 px de large, la maquette HTML
passe les fiches en rangée au-dessus de la transcription ; la vue Tkinter,
elle, ne descend pas sous 900 px et garde sa colonne.

**Piège à retenir** : toute largeur mesurée dans la maquette HTML doit être
re-mesurée en Tkinter. Les deux moteurs ne donnent pas les mêmes métriques
pour une même famille de polices.

### Micro-états

- **Sélection** : point rouge en haut de la fiche + filet rouge + carton soulevé.
- **Occupé** : le curseur de saisie clignote dans la transcription, le champ passe en
  lecture seule, le bouton affiche `…`.
- **Erreur** : ligne `SYSTÈME` en gris, jamais de boîte de dialogue.
- **Verdict** : ligne rouge tampon, gras, avec le score en chiffres tabulaires.

---

## 3. Prompts d'images

Tous les prompts sont en anglais (les modèles y répondent mieux) et calibrés pour
Midjourney / Flux / SDXL. Les paramètres Midjourney sont donnés entre parenthèses.

### 3.1 — Portraits des suspects (le cœur de l'identité)

Quatre prompts, un par suspect. Le style doit être **rigoureusement identique** :
photo d'identité photocopiée, cadrage buste, fond neutre, grain de copie.

**Style commun à coller en fin de chaque prompt :**

```
photocopied ID photograph, 1970s French police file, black and white halftone
with visible dot screen, high contrast, slight paper grain and toner smudges,
bust framing, subject facing camera, neutral grey backdrop, no props,
no text, no border, flat even lighting, 3:4 portrait
--ar 3:4 --style raw --s 150
```

**01 — Hélène Vasseur, professeure de piano**
```
A woman in her late forties, sharp and severe, hair pulled back in a tight bun,
thin lips, wearing a high-collared dark blouse, gaze slightly off-camera as if
listening to something. [STYLE COMMUN]
```

**02 — Bastien Roux, élève de percussions**
```
A young man around twenty, lanky, messy hair falling over his forehead,
slightly open mouth as if caught mid-sentence, wearing a worn denim jacket
over a t-shirt. [STYLE COMMUN]
```

**03 — Nadia Belkacem, administratrice**
```
A woman in her thirties, warm smile that does not reach the eyes, neat bob cut,
pearl earrings, wearing a structured cardigan, hands folded in front of her.
[STYLE COMMUN]
```

**04 — Gaspard Lenoir, gardien de nuit**
```
An older man around sixty, heavy jowls, tired suspicious eyes, flat cap,
thick moustache, wearing a night watchman's uniform with a badge.
[STYLE COMMUN]
```

**Négatif (SDXL / Flux) :**
```
color, modern digital photo, smooth skin, studio lighting, smiling teeth,
text, watermark, logo, frame, border, blurry, low contrast
```

> **Astuce cohérence :** générer les quatre dans la même session avec une `--seed`
> fixe, ou utiliser un `--cref` (Midjourney) / IP-Adapter (SDXL) sur le premier
> portrait pour verrouiller le grain et le cadrage.

### 3.2 — Texture de papier (fond de l'application)

```
Extreme close-up of aged off-white paper, subtle fibre grain, faint foxing spots,
very low contrast, evenly lit, no shadows, seamless tileable texture,
muted warm beige #E1CDB6, 1:1
--ar 1:1 --tile --s 50
```

Variante « copie carbone » pour la feuille de transcription :

```
Extreme close-up of a carbon-copy sheet, cool grey #C5C2BA, faint
typewriter ghosting, thin horizontal ruled lines barely visible, seamless
tileable, very low contrast, 1:1
--ar 1:1 --tile --s 50
```

### 3.3 — Logo / titre

```
Wordmark "ALIBI" set in a heavy condensed grotesque, letterpress printed in
near-black ink on aged paper, slight ink bleed and uneven impression, one letter
slightly misregistered in red, no other elements, centred, generous margins
--ar 3:1 --style raw --s 100
```

Variante tampon (pour l'écran de verdict) :

```
Rubber stamp reading "AFFAIRE CLASSÉE" in worn red ink, rotated three degrees,
uneven pressure, ink gaps and spatter, on aged paper, no other elements
--ar 2:1 --style raw --s 100
```

### 3.4 — Illustration d'ambiance (écran d'accueil / chargement)

```
A grand piano in an empty conservatory practice room at night, seen through a
half-open door, single cold light from a corridor, dust in the air, deep
shadows, muted desaturated palette of grey-green and carbon blue, cinematic
wide shot, 35mm, grain, no people
--ar 16:9 --style raw --s 200
```

Déclinaisons par affaire (à générer au fil des lieux) :

```
[LIEU], empty at night, one cold light source, no people, muted desaturated
palette, cinematic wide shot, 35mm film grain, evidence of a recent event
without showing violence
--ar 16:9 --style raw --s 200
```

### 3.5 — Icônes (jeu de 6, même main)

```
Minimal line icons drawn with a typewriter ribbon, 2px uneven stroke, near-black
on transparent, slightly imperfect hand-drawn geometry: magnifying glass,
fingerprint, clock, envelope, key, stamp. Consistent stroke weight, no fill,
no colour, 1:1 grid
--ar 1:1 --style raw --s 50
```

### 3.6 — Écran vide / première partie

```
A blank case file folder open on a desk, kraft paper, a typewriter beside it
with a single sheet, a red pencil, cold morning light from the left, top-down
slight angle, muted palette, no people, no text
--ar 16:9 --style raw --s 150
```

---

## 4. Prompts UI/UX (à donner à un assistant de design ou de code)

### 4.1 — Refonte complète de l'écran de jeu

```
Redesign the main screen of a French deduction game called ALIBI, built in
Python/Tkinter. The player interrogates four suspects and confronts them.

Art direction: a 1970s French police case file — carbon copy paper, typewriter
type, index cards, rubber stamps. Not a "dark detective" cliché: no neon, no
film-noir gradients, no glassmorphism.

Constraints:
- Palette: paper #E1CDB6, carbon copy #C5C2BA, ink #23211E, carbon blue #2B4A63,
  stamp red #AB4837, machine grey #564E45, kraft #BE9467.
- Type: Archivo Narrow for labels and headings (uppercase, tracked .12em),
  Courier Prime for the transcript and all numbers.
- Zero border-radius, zero soft shadow. One hard offset shadow only on the
  selected card.
- Layout: fixed 380px left column with four suspect cards in a 2x2 grid
  (photo, name, role, question tally), then three full-width buttons
  (Confronter / Accuser / Nouvelle affaire). Right side: a transcript sheet with
  a 116px author gutter (SYSTÈME, VOUS, HÉLÈNE…) and a single-line input at the
  bottom with a ">" prompt.
- Header: case number, case title, location and time, then four stats
  (Potentiel, Questions, Confrontations, Temps) in tabular figures.
- Selection state: a red dot at the top of the card, red border, card lifted 1px.
- Busy state: blinking block cursor in the transcript, input disabled.
- No modal dialogs: errors and verdicts print as transcript lines.
- Must remain implementable in Tkinter with the standard library only
  (Canvas, Frame, Label, Entry, Text with tags). No external assets required —
  photos are optional and degrade to a hatched placeholder.

Deliver: a component inventory, the exact colour and type tokens, and the
Tkinter widget tree with grid/pack geometry.
```

### 4.2 — Écran de verdict

```
Design the end-of-game verdict screen for ALIBI. Two states: solved and failed.

Direction: a rubber stamp pressed onto the case file. The transcript stays
visible above; the verdict is printed into it as a red line, then a full-width
band appears below with the final score in large tabular figures, the time, and
the culprit's name if the player was wrong.

- Solved: stamp reads "AFFAIRE RÉSOLUE", carbon blue.
- Failed: stamp reads "RATÉ", stamp red, with the culprit's name in the
  transcript.
- No confetti, no celebration animation. One deliberate motion: the stamp
  lands (scale 1.15 → 1, 120ms, ease-out) with a 2px ink offset.
- Buttons: "Nouvelle affaire" (primary), "Voir le palmarès" (secondary).
```

### 4.3 — Écran de chargement / génération d'affaire

```
Design the loading state while the AI invents a case (2–8 seconds).

Direction: a typewriter typing a blank case file. Show the case number being
stamped, then the title appearing letter by letter in Courier Prime, with a
blinking block cursor. No spinner, no progress bar, no skeleton cards.

Copy: "L'IA invente une affaire…" then the title, then "Quatre suspects. Une
seule vérité."
```

### 4.4 — Palmarès

```
Design the high-score panel for ALIBI, shown in the left column under the
buttons. Direction: a handwritten ledger page. Five rows, tabular figures,
score / time / solved mark / case title truncated at 16 characters.
Header "MEILLEURS SCORES" in tracked uppercase. Empty state: "(aucune partie)"
in machine grey, plus a one-line invitation to start a case.
```

---

## 5. Traduction en Tkinter (notes d'implémentation)

Tkinter ne sait pas faire de filets fins ni de coins nets sans `Canvas`. Trois
options, par ordre de coût :

1. **Rapide (1 h)** — garder les widgets natifs, appliquer les couleurs et les
   polices, remplacer la `Listbox` par quatre `Frame` cliquables contenant un
   `Canvas` (photo) + deux `Label`. Les filets deviennent des `Frame(height=1,
   bg=filet)`.
2. **Moyen (1 j)** — tout dessiner dans un `Canvas` unique : fiches, filets,
   transcription, curseur clignotant via `after()`. Le plus fidèle à la maquette,
   et le seul moyen d'avoir le point rouge et l'ombre dure.
3. **Long** — passer à `ttk` avec un thème custom, ou à un rendu HTML embarqué.
   À éviter : ça casse la contrainte « bibliothèque standard uniquement ».

Recommandation : **option 2**. Le `Canvas` unique est aussi le plus simple à
tester (on peut simuler des clics par coordonnées) et il rend le grain de papier
gratuitement avec une image `PhotoImage` en fond.

Polices : Archivo Narrow et Courier Prime ne sont pas garanties sur Windows.
Prévoir une chaîne de repli `("Archivo Narrow", "Arial Narrow", "Segoe UI")` et
`("Courier Prime", "Courier New", "Consolas")`, et charger les `.ttf` depuis
`assets/polices/` avec `AddFontResourceExW` si présents.

**Le piège du DPI.** Tk convertit une taille en points par `scaling / 72`. Sur
un écran à 125 %, `scaling` vaut 1,6683 : « Arial Narrow 9 » mesure 119 px au
lieu de 105, et toute la grille en pixels déborde. `theme.caler_echelle()` fixe
`tk scaling` à 1,3333 avant de construire les polices. Sans cela, chaque
libellé est 25 % trop large sur un écran haute densité — et le défaut ne se
voit pas sur un écran à 100 %.

---

## 6. État de production

Tout ce qui suit est produit et versionné dans `assets/`, par
`outils/preparer_assets.py` (Pillow, build uniquement — le jeu n'a aucune
dépendance).

- [ ] Les 4 portraits (§3.1) — **retirés** : la fiche porte un numéro de
      dossier, pas un visage. Les prompts restent ci-dessus pour mémoire.
- [x] Les textures de papier (§3.2) → `assets/textures/`, pavées en miroir
- [x] Le wordmark et les tampons (§3.3) → `assets/logo/`, dont une variante
      composée sur le gris de la copie pour se poser sans rectangle visible
- [x] Les 6 icônes (§3.5) → `assets/icones/` — l'horloge sert au compteur de
      génération ; les cinq autres attendent un écran qui leur donne un sens
- [x] Une illustration par lieu (§3.4) → `assets/ambiances/` — affichée à la
      place des fiches pendant la génération
- [x] L'implémentation Tkinter (option 2, §5) → `alibi/ui.py`, `rendu.py`,
      `theme.py`

Tous les assets livrés sont produits. Voir [`AUDIT.md`](AUDIT.md) §3.5 pour
l'emploi des icônes et le défaut de recadrage corrigé au passage.
