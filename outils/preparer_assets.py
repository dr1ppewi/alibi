"""Prépare les assets bruts pour Tkinter.

Tkinter ne sait ni redimensionner ni faire de transparence alpha. Ce script
fait le travail une fois pour toutes : recadrage, redimensionnement, détourage
des icônes, et pavage des textures en un fond de grande taille.

Usage : python outils/preparer_assets.py [source]

Nécessite Pillow, uniquement pour cette étape de build. Le jeu, lui, n'en a
aucun besoin : il charge les PNG produits avec `tk.PhotoImage`.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "assets"
SOURCE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"C:\Users\bouss\Downloads\alibi_assets")

# taille des fonds pavés : couvre la plus grande fenêtre raisonnable
FOND = (1920, 1200)
BANDE = (1920, 96)


def _dossier(nom: str) -> Path:
    chemin = SORTIE / nom
    chemin.mkdir(parents=True, exist_ok=True)
    return chemin


def recadrer_couverture(im: Image.Image, taille: tuple[int, int]) -> Image.Image:
    """Redimensionne en couvrant la cible, puis recadre au centre."""
    largeur, hauteur = taille
    ratio = max(largeur / im.width, hauteur / im.height)
    redimensionnee = im.resize(
        (max(1, round(im.width * ratio)), max(1, round(im.height * ratio))),
        Image.LANCZOS)
    gauche = (redimensionnee.width - largeur) // 2
    haut = (redimensionnee.height - hauteur) // 2
    return redimensionnee.crop((gauche, haut, gauche + largeur, haut + hauteur))


def recadrer_haut(im: Image.Image, taille: tuple[int, int],
                  biais: float = 0.12) -> Image.Image:
    """Comme `recadrer_couverture`, mais garde le visage.

    Les variantes compactes d'un portrait rognent le buste, pas la tête : on
    recadre depuis le haut, avec un léger biais pour ne pas coller le crâne au
    bord supérieur.
    """
    largeur, hauteur = taille
    ratio = max(largeur / im.width, hauteur / im.height)
    redimensionnee = im.resize(
        (max(1, round(im.width * ratio)), max(1, round(im.height * ratio))),
        Image.LANCZOS)
    gauche = (redimensionnee.width - largeur) // 2
    marge = max(0, redimensionnee.height - hauteur)
    haut = int(marge * biais)
    return redimensionnee.crop((gauche, haut, gauche + largeur, haut + hauteur))


def detourer(im: Image.Image, seuil: int = 150) -> Image.Image:
    """Rend transparent le fond clair d'un dessin à l'encre.

    Les icônes sont des traits noirs sur papier beige : on prend la luminance
    comme canal alpha inversé, ce qui conserve l'anticrénelage du trait.
    """
    gris = im.convert("L")
    alpha = gris.point(lambda v: 0 if v > seuil else 255 - v)
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.6))
    resultat = Image.new("RGBA", im.size, (35, 33, 30, 0))
    resultat.putalpha(alpha)
    return resultat


def _taches(masque: Image.Image) -> list[tuple[int, tuple[int, int, int, int]]]:
    """Composantes connexes du masque : (aire, boîte englobante)."""
    largeur, hauteur = masque.size
    pixels = masque.load()
    vus = bytearray(largeur * hauteur)
    taches = []
    for y0 in range(hauteur):
        for x0 in range(largeur):
            if vus[y0 * largeur + x0] or not pixels[x0, y0]:
                continue
            pile = [(x0, y0)]
            vus[y0 * largeur + x0] = 1
            aire = 0
            gauche = droite = x0
            haut = bas = y0
            while pile:
                x, y = pile.pop()
                aire += 1
                gauche, droite = min(gauche, x), max(droite, x)
                haut, bas = min(haut, y), max(bas, y)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < largeur and 0 <= ny < hauteur:
                            i = ny * largeur + nx
                            if not vus[i] and pixels[nx, ny]:
                                vus[i] = 1
                                pile.append((nx, ny))
            taches.append((aire, (gauche, haut, droite + 1, bas + 1)))
    return taches


def recadrer_contenu(im: Image.Image, marge: int = 2) -> Image.Image:
    """Recadre sur le dessin, en écartant les fragments d'icônes voisines.

    Les sources ont été découpées dans une planche : chaque fichier contient
    parfois un morceau du dessin d'à côté — un point isolé à droite, qui
    restait collé au bord de l'icône produite.

    On ne peut pas garder la seule plus grande tache : une empreinte est faite
    de crêtes séparées, et une horloge a des aiguilles détachées du cadran.
    On garde donc la plus grande tache *et* toutes celles dont la boîte
    recoupe la sienne, puis on recadre sur leur union. Le fragment voisin,
    lui, ne recoupe rien.
    """
    alpha = im.getchannel("A")
    masque = alpha.point(lambda v: 255 if v > 40 else 0)
    taches = _taches(masque)
    if not taches:
        return im
    taches.sort(reverse=True)
    _, (g, h, d, b) = taches[0]
    for _, (g2, h2, d2, b2) in taches[1:]:
        if g2 < d and d2 > g and h2 < b and b2 > h:
            g, h = min(g, g2), min(h, h2)
            d, b = max(d, d2), max(b, b2)
    return im.crop((max(0, g - marge), max(0, h - marge),
                    min(im.width, d + marge), min(im.height, b + marge)))


def carre(im: Image.Image, taille: int) -> Image.Image:
    """Centre le dessin dans un carré transparent, sans le déformer."""
    ratio = min(taille / im.width, taille / im.height)
    redimensionnee = im.resize(
        (max(1, round(im.width * ratio)), max(1, round(im.height * ratio))),
        Image.LANCZOS)
    canevas = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    canevas.paste(redimensionnee,
                  ((taille - redimensionnee.width) // 2,
                   (taille - redimensionnee.height) // 2), redimensionnee)
    return canevas


def detourer_encre(im: Image.Image, couleur=(35, 33, 30),
                   seuil: int = 200, gain: float = 2.6) -> Image.Image:
    """Détoure une impression à l'encre sur papier, en gardant l'anticrénelage.

    Le papier est clair (vert ≈ 200), l'encre sombre. On prend l'écart au
    papier comme canal alpha : le grain du papier disparaît, le trait reste
    net, et l'image peut se poser sur n'importe quel fond.
    """
    vert = im.convert("RGB").getchannel("G")
    alpha = vert.point(lambda v: max(0, min(255, int((seuil - v) * gain))))
    resultat = Image.new("RGBA", im.size, (*couleur, 0))
    resultat.putalpha(alpha)
    return resultat


def detourer_tampon(im: Image.Image, couleur=(171, 72, 55),
                    seuil: int = 200, gain: float = 2.6) -> Image.Image:
    """Détoure un tampon rouge : même principe, encre rouge sur papier clair."""
    return detourer_encre(im, couleur, seuil, gain)


def tampon_texte(texte: str, taille: tuple[int, int],
                 couleur=(171, 72, 55), police: str = "arialbd.ttf",
                 corps: int = 54, angle: float = -4.0) -> Image.Image:
    """Fabrique un tampon encreur : cadre double, texte, usure.

    Les assets livrés n'ont qu'un tampon (« AFFAIRE CLASSÉE »). Le verdict
    raté a besoin du sien. On le dessine avec la même encre et la même usure
    plutôt que d'emprunter le tampon de réussite.
    """
    import random
    from PIL import ImageDraw, ImageFont

    largeur, hauteur = taille
    calque = Image.new("RGBA", (largeur * 2, hauteur * 2), (0, 0, 0, 0))
    dessin = ImageDraw.Draw(calque)
    marge = 26
    dessin.rectangle((marge, marge, largeur * 2 - marge, hauteur * 2 - marge),
                     outline=(*couleur, 255), width=7)
    dessin.rectangle((marge + 14, marge + 14, largeur * 2 - marge - 14,
                      hauteur * 2 - marge - 14), outline=(*couleur, 255), width=3)
    try:
        fonte = ImageFont.truetype(police, corps * 2)
    except OSError:
        fonte = ImageFont.load_default()
    boite = dessin.textbbox((0, 0), texte, font=fonte)
    dessin.text(((largeur * 2 - (boite[2] - boite[0])) // 2 - boite[0],
                 (hauteur * 2 - (boite[3] - boite[1])) // 2 - boite[1]),
                texte, font=fonte, fill=(*couleur, 255))

    # usure : des trous d'encre, comme un tampon mal encré. Les taches sont
    # groupées en petits amas, sinon le grain régulier ressemble à du bruit.
    hasard = random.Random(7)
    alpha = calque.getchannel("A")
    pixels = alpha.load()
    for _ in range(largeur * hauteur // 40):
        cx = hasard.randrange(calque.width)
        cy = hasard.randrange(calque.height)
        for _ in range(hasard.randint(2, 9)):
            x = min(calque.width - 1, max(0, cx + hasard.randint(-3, 3)))
            y = min(calque.height - 1, max(0, cy + hasard.randint(-3, 3)))
            if pixels[x, y]:
                pixels[x, y] = hasard.choice((0, 30, 70, 120, 190))
    calque.putalpha(alpha)

    calque = calque.resize(taille, Image.LANCZOS).rotate(angle, expand=False,
                                                         resample=Image.BICUBIC)
    return calque


def paver(im: Image.Image, taille: tuple[int, int]) -> Image.Image:
    """Répète une texture jusqu'à couvrir la taille demandée.

    Simple copie : les bords ne se raccordent pas et une couture verticale
    traverse l'écran. Conservé pour comparaison ; `paver_miroir` est utilisé.
    """
    largeur, hauteur = taille
    fond = Image.new("RGB", taille)
    for y in range(0, hauteur, im.height):
        for x in range(0, largeur, im.width):
            fond.paste(im, (x, y))
    return fond


def rogner_bords(im: Image.Image, part: float = 0.06) -> Image.Image:
    """Retire le liseré sombre que les textures ont sur leurs quatre bords.

    Les sources sont des scans de feuille : le bord est assombri par l'ombre
    du scan. Répété ou reflété, ce liseré dessine une grille sur l'écran. On
    ne garde que le cœur du papier.
    """
    dx = max(1, round(im.width * part))
    dy = max(1, round(im.height * part))
    return im.crop((dx, dy, im.width - dx, im.height - dy))


def paver_miroir(im: Image.Image, taille: tuple[int, int]) -> Image.Image:
    """Pave une texture en miroir : aucune couture visible.

    Chaque tuile alterne l'image et son reflet horizontal puis vertical. Les
    bords se raccordent exactement, donc le grain de papier reste continu sur
    toute la fenêtre — ce qu'une simple répétition ne donne pas.
    """
    largeur, hauteur = taille
    motif = Image.new("RGB", (im.width * 2, im.height * 2))
    motif.paste(im, (0, 0))
    motif.paste(im.transpose(Image.FLIP_LEFT_RIGHT), (im.width, 0))
    motif.paste(im.transpose(Image.FLIP_TOP_BOTTOM), (0, im.height))
    motif.paste(im.transpose(Image.ROTATE_180), (im.width, im.height))
    fond = Image.new("RGB", taille)
    for y in range(0, hauteur, motif.height):
        for x in range(0, largeur, motif.width):
            fond.paste(motif, (x, y))
    return fond


def main() -> int:
    if not SOURCE.is_dir():
        print(f"Source introuvable : {SOURCE}")
        return 1

    # ---------- portraits ----------
    # Quatre hauteurs, largeur fixe : le portrait occupe toute la largeur du
    # carton (theme.FICHE_L - 2 = 158). La fiche choisit la plus grande
    # variante qui tient dans la place disponible.
    portraits = _dossier("portraits")
    noms = {
        "01_helene_vasseur.png": "Hélène Vasseur",
        "02_bastien_roux.png": "Bastien Roux",
        "03_nadia_belkacem.png": "Nadia Belkacem",
        "04_gaspard_lenoir.png": "Gaspard Lenoir",
    }
    # 160 = hauteur exacte du portrait dans une fiche nominale
    # (theme.FICHE_H 220 - theme.BLOC_TEXTE_FICHE 60). Sans cette variante,
    # la vue retombait sur 140 et laissait une bande grise sous le portrait.
    variantes = (("", 172), ("_plein", 160), ("_moyen", 140), ("_compact", 112),
                 ("_mini", 72))
    for fichier, nom in noms.items():
        with Image.open(SOURCE / "portraits" / fichier) as im:
            source = im.convert("RGB")
            for suffixe, hauteur in variantes:
                vignette = recadrer_haut(source, (158, hauteur))
                # léger virage sépia pour coller au papier
                vignette = ImageChops.multiply(
                    vignette, Image.new("RGB", vignette.size, (245, 232, 214)))
                vignette.save(portraits / f"{nom}{suffixe}.png", optimize=True)
            # Bandeau des fiches courtes : 158 × 72, cadré sur les yeux et non
            # sur le haut du crâne. Un recadrage haut donnait une bande de
            # front et de cheveux, le visage coupé au nez.
            bandeau = recadrer_haut(source, (158, 72), biais=0.30)
            bandeau = ImageChops.multiply(
                bandeau, Image.new("RGB", bandeau.size, (245, 232, 214)))
            bandeau.save(portraits / f"{nom}_bandeau.png", optimize=True)
    print(f"portraits : {len(noms)} × {len(variantes) + 1} tailles")

    # ---------- textures ----------
    textures = _dossier("textures")
    with Image.open(SOURCE / "textures" / "papier_dossier.png") as im:
        paver_miroir(rogner_bords(im.convert("RGB")), FOND).save(
            textures / "fond_papier.png", optimize=True)
    with Image.open(SOURCE / "textures" / "papier_carbone.png") as im:
        paver_miroir(rogner_bords(im.convert("RGB")), FOND).save(
            textures / "fond_carbone.png", optimize=True)
    print("textures : 2 fonds pavés en miroir, bords rognés")

    # ---------- logo ----------
    # Détourés : le wordmark se pose sur le bandeau, le tampon sur la feuille.
    # Tkinter ne redimensionne pas une image : chaque taille utile est produite.
    logo = _dossier("logo")
    with Image.open(SOURCE / "logo" / "alibi_wordmark.png") as im:
        source = im.convert("RGB")
        detourer_encre(recadrer_couverture(source, (300, 107))).save(
            logo / "alibi_wordmark.png", optimize=True)
        detourer_encre(recadrer_couverture(source, (120, 43))).save(
            logo / "alibi_marque.png", optimize=True)
    with Image.open(SOURCE / "logo" / "affaire_classee_stamp.png") as im:
        source = recadrer_couverture(im.convert("RGB"), (260, 139))
        tampons = {"affaire_classee": detourer_tampon(source)}
    # le verdict raté a son propre tampon, dessiné avec la même encre
    tampons["verdict_rate"] = tampon_texte("RATÉ", (260, 139))
    for nom, tampon in tampons.items():
        tampon.save(logo / f"{nom}.png", optimize=True)
        # variante composée sur le gris de la copie carbone : posée sur la
        # feuille de transcription, elle s'y fond sans rectangle visible.
        # Tkinter compose une image sur le fond du Canvas, pas sur les items
        # dessinés dessous.
        plaque = Image.new("RGBA", tampon.size, (197, 194, 186, 255))
        plaque.alpha_composite(tampon)
        plaque.convert("RGB").save(logo / f"{nom}_copie.png", optimize=True)
    print("logo : 5")

    # ---------- icônes ----------
    icones = _dossier("icones")
    for fichier in sorted((SOURCE / "icones").glob("*.png")):
        with Image.open(fichier) as im:
            dessin = recadrer_contenu(detourer(im.convert("RGB")))
            carre(dessin, 28).save(icones / fichier.name, optimize=True)
    print(f"icônes : {len(list(icones.glob('*.png')))}")

    # ---------- ambiances ----------
    ambiances = _dossier("ambiances")
    for fichier in sorted((SOURCE / "ambiances").glob("*.png")):
        with Image.open(fichier) as im:
            recadrer_couverture(im.convert("RGB"), (320, 200)).save(
                ambiances / fichier.name, optimize=True)
    print(f"ambiances : {len(list(ambiances.glob('*.png')))}")

    # ---------- éléments d'interface ----------
    ui = _dossier("ui")
    with Image.open(SOURCE / "ui" / "bande_tampon.png") as im:
        recadrer_couverture(im.convert("RGB"), (300, 59)).save(
            ui / "bande_tampon.png", optimize=True)
    with Image.open(SOURCE / "ui" / "etiquette.png") as im:
        recadrer_couverture(im.convert("RGB"), (120, 59)).save(
            ui / "etiquette.png", optimize=True)
    # Bandeau kraft : le grain du papier dossier teinté en kraft. Découper la
    # chemise elle-même laissait des coutures à chaque répétition ; ici le
    # grain est continu et la teinte vient d'une multiplication.
    with Image.open(SOURCE / "textures" / "papier_dossier.png") as im:
        grain = rogner_bords(im.convert("RGB"))
        bande = paver_miroir(grain, BANDE)
        teinte = Image.new("RGB", bande.size, (190, 148, 103))
        ImageChops.multiply(bande, teinte).save(ui / "bande_kraft.png", optimize=True)
    print("ui : 3")

    print(f"\nAssets prêts dans {SORTIE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
