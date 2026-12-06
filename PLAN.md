# ALIBI — état du projet

Mis à jour le 6 décembre 2026. **Tous les chantiers bloquants sont terminés.**
Ce document liste ce qui reste, par ordre de valeur.

---

## Ce qui est fait

### Moteur et fournisseur

- Génération ramenée de 65 s à **26 s de médiane** (contraintes de longueur
  strictes dans le prompt système).
- Variété garantie : axes lieu / époque / mobile / forme du titre tirés par
  graine. Vérifié sur 12 affaires, aucun doublon.
- `claude-smart` retenu sur `api.zaino-ai.com` après comparaison des trois
  modèles sérieux sur des parties complètes.
- Lecture JSON tolérante : blocs markdown, texte autour, réponses tronquées,
  virgules finales, guillemets échappés.
- Disjoncteur à cooldown de 45 s, repli exponentiel renforcé sur les 5xx.
- Deux tentatives de génération avant d'abandonner.

### Interface

- Refonte complète dans `ui.py` + `theme.py` : bandeau de PV, fiches suspects
  avec photo et compteur, transcription à gouttière d'auteur, boutons à filet
  double, verdict tamponné.
- Aucun `messagebox` : tout s'imprime dans le flux.
- Processus DPI-aware : texte net et fenêtre qui tient sur l'écran.
- Grille de fiches défilante sur fenêtre courte.
- Dégradation propre sans assets (portraits hachurés).

### Robustesse

- Chemins ancrés sur le paquet : le jeu démarre depuis n'importe quel dossier.
- Écritures atomiques pour `affaires_demo.json` et `palmares.json`.
- `palmares.lire` valide les types : un fichier édité à la main ne fait plus
  planter le tri.
- `--graine` respecté en mode archive.
- **70 tests** en 60 ms, sans réseau ni fenêtre.

### Distribution

- `pyproject.toml`, `LICENSE` MIT, `.gitignore`, `.env.example`.
- `pip install .` vérifié dans un venv propre : `alibi`, `alibi archives`,
  `alibi test` fonctionnent depuis un autre dossier.
- 12 affaires hors ligne, toutes vérifiées jouables (indices distincts,
  coupable valide, rôles distincts).

---

## Ce qui reste

### 1. Assets graphiques (le seul vrai manque)

Les prompts sont prêts dans [`maquette/PROMPTS.md`](maquette/PROMPTS.md),
`assets/` est vide. L'interface fonctionne sans, mais elle est nue.

- [ ] 4 portraits par affaire → `assets/portraits/<nom du suspect>.png`
      (chargement automatique, aucun code à toucher)
- [ ] Texture de papier → `assets/textures/papier.png`
- [ ] Wordmark → `assets/logo/alibi.png`
- [ ] 6 icônes → `assets/icones/`
- [ ] Polices Archivo Narrow et Courier Prime → `assets/polices/*.ttf`
      (chargées automatiquement si présentes)

### 2. Écran de chargement

26 s d'attente muette reste long. Aujourd'hui : une ligne « L'IA invente une
affaire… » puis rien.

- [ ] Machine à écrire qui compose le titre lettre par lettre
- [ ] Numéro de PV tamponné
- [ ] Bouton « Annuler » qui rend la main proprement

### 3. Dépôt git

- [ ] `git init` + premier commit
- [ ] Vérifier que `.env` et `palmares.json` ne sont pas suivis

### 4. Finitions

- [ ] `python -m alibi cout` : chiffres réels (fait) mais pas de suivi cumulé
- [ ] Journal `ALIBI_DEBUG=1` : latence par appel, modèle, jetons
- [ ] Difficulté variable : le barème est fixe aujourd'hui
- [ ] Test d'intégration marqué `@unittest.skipUnless(ALIBI_CLE)`

---

## Ordre conseillé

| # | Chantier | Effort | Valeur |
| --- | --- | --- | --- |
| 1 | Assets graphiques | 2 h | la finition visuelle |
| 2 | Écran de chargement | 3 h | le confort d'attente |
| 3 | Dépôt git | 15 min | la sécurité du code |
| 4 | Finitions | 2 h | le polish |

---

## Ce qu'il ne faut pas faire

- **Ne pas ajouter de dépendance externe.** La bibliothèque standard seule est
  ce qui rend le projet installable partout et testable sans réseau.
- **Ne pas mettre la logique de jeu dans `ui.py`.** Le moteur est testable parce
  qu'il ignore Tkinter.
- **Ne pas committer `.env`.** La clé a circulé en clair dans une conversation :
  la régénérer avant toute publication.
