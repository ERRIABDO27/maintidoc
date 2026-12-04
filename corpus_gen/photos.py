"""« Photographies » synthétiques rendues avec Pillow : panneaux de commande,
plaques signalétiques, réservoir séparateur. Perspective, éclairage, bruit et
flou simulent une prise de vue au smartphone ; les variantes (seed, angle,
reflet) servent aux photos de requête de l'évaluation.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONT = "C:/Windows/Fonts/arial.ttf"
FONTB = "C:/Windows/Fonts/arialbd.ttf"
MONO = "C:/Windows/Fonts/consola.ttf"
COUL = {"vert": (40, 200, 70), "orange": (245, 110, 0), "rouge": (225, 30, 35), "off": (70, 70, 70)}


def _f(path, size):
    return ImageFont.truetype(path, size)


def _fond(w, h, rng):
    base = np.linspace(150, 205, h)[:, None] * np.ones((1, w))
    img = np.stack([base * 0.95, base * 0.97, base], axis=-1) + rng.normal(0, 6, (h, w, 3))
    return Image.fromarray(np.clip(img, 0, 255).astype("uint8"))


def _metal(w, h, rng, teinte=(185, 190, 196)):
    stripes = rng.normal(0, 7, (1, w)) * np.ones((h, 1))
    arr = np.stack([np.full((h, w), c, float) for c in teinte], -1) + stripes[..., None] + rng.normal(0, 3, (h, w, 3))
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))


def _perspective(img, rng, force):
    w, h = img.size
    d = force * w
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    dst = [(rng.uniform(0, d), rng.uniform(0, d)), (w - rng.uniform(0, d), rng.uniform(0, d)),
           (w - rng.uniform(0, d), h - rng.uniform(0, d)), (rng.uniform(0, d), h - rng.uniform(0, d))]
    a = []
    for (x, y), (u, v) in zip(dst, src):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); a.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    coeffs = np.linalg.solve(np.array(a, float), np.array([c for p in src for c in p], float))
    return img.transform((w, h), Image.PERSPECTIVE, coeffs, Image.BICUBIC, fillcolor=(90, 90, 90))


def _finition(img, rng, lumiere=1.0, flou=0.8, reflet=False, bruit=7):
    if reflet:
        w, h = img.size
        glare = Image.new("L", (w, h), 0)
        ImageDraw.Draw(glare).ellipse((w * 0.45, h * 0.05, w * 0.95, h * 0.55), fill=235)
        glare = glare.filter(ImageFilter.GaussianBlur(70))
        img = Image.composite(Image.new("RGB", (w, h), (255, 255, 250)), img, glare)
    img = ImageEnhance.Brightness(img).enhance(lumiere).filter(ImageFilter.GaussianBlur(flou))
    arr = np.asarray(img, float) + rng.normal(0, bruit, (img.size[1], img.size[0], 3))
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))


def photo_panneau(out: Path, marque: str, modele: str, equipement: str, voyants: list[tuple[str, str, str]],
                  afficheur: str, seed=0, perspective=0.06, lumiere=1.0, reflet=False, flou=0.8, recadrage=None):
    rng = np.random.default_rng(seed)
    W, H = 1600, 1100
    img = _fond(W, H, rng)
    panel = _metal(1300, 800, rng)
    d = ImageDraw.Draw(panel)
    d.rectangle((0, 0, 1299, 799), outline=(60, 60, 60), width=8)
    for x, y in [(30, 30), (1270, 30), (30, 770), (1270, 770)]:
        d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=(120, 120, 120), outline=(50, 50, 50))
    d.text((70, 60), marque, font=_f(FONTB, 64), fill=(25, 50, 90))
    d.text((70, 140), f"{modele}   –   {equipement}", font=_f(FONT, 40), fill=(30, 30, 30))
    d.rectangle((760, 60, 1230, 200), fill=(22, 40, 22), outline=(10, 10, 10), width=6)
    d.text((790, 95), afficheur, font=_f(MONO, 62), fill=(130, 255, 60) if afficheur.strip() else (22, 40, 22))
    glow = Image.new("RGB", panel.size, (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i, (rep, coul, lib) in enumerate(voyants):
        cx, cy = 190 + i * 300, 420
        c = COUL.get(coul, COUL["off"])
        d.ellipse((cx - 75, cy - 75, cx + 75, cy + 75), fill=(40, 40, 40))
        d.ellipse((cx - 60, cy - 60, cx + 60, cy + 60), fill=c if coul != "off" else (85, 85, 85))
        if coul != "off":
            gd.ellipse((cx - 120, cy - 120, cx + 120, cy + 120), fill=c)
            d.ellipse((cx - 30, cy - 40, cx - 8, cy - 22), fill=tuple(min(255, v + 60) for v in c))
        d.text((cx - 25, cy + 95), rep, font=_f(FONTB, 40), fill=(20, 20, 20))
        d.text((cx - 110, cy + 150), lib, font=_f(FONT, 28), fill=(30, 30, 30))
    panel =Image.fromarray(np.clip(np.asarray(panel, float) + np.asarray(glow.filter(ImageFilter.GaussianBlur(35)),
                                                                            float) * 0.30, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(panel)
    d.ellipse((1060, 380, 1230, 550), fill=(200, 25, 25), outline=(40, 40, 40), width=8)
    d.ellipse((1020, 340, 1270, 590), outline=(240, 200, 0), width=14)
    d.text((1010, 610), "ARRÊT D'URGENCE", font=_f(FONTB, 26), fill=(20, 20, 20))
    img.paste(panel, (150, 150))
    img = _perspective(img, rng, perspective)
    if recadrage:
        img = img.crop(recadrage).resize((W, H))
    img = _finition(img, rng, lumiere, flou, reflet)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=85)


def photo_plaque(out: Path, lignes: list[str], seed=0, perspective=0.05, flou=0.9, lumiere=1.0):
    rng = np.random.default_rng(seed)
    W, H = 1400, 950
    img = _fond(W, H, rng)
    plate = _metal(1100, 680, rng, (205, 205, 200))
    d = ImageDraw.Draw(plate)
    d.rectangle((0, 0, 1099, 679), outline=(80, 80, 80), width=6)
    for x, y in [(25, 25), (1075, 25), (25, 655), (1075, 655)]:
        d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(110, 110, 110))
    d.text((60, 40), lignes[0], font=_f(FONTB, 58), fill=(20, 20, 20))
    for i, l in enumerate(lignes[1:]):
        d.text((60, 140 + i * 62), l, font=_f(FONT, 40), fill=(35, 35, 35))
    img.paste(plate, (150, 130))
    img = _perspective(img, rng, perspective)
    img = _finition(img, rng, lumiere, flou)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=85)


def photo_separateur(out: Path, modele: str, seed=0, perspective=0.05, flou=0.9, lumiere=1.0):
    rng = np.random.default_rng(seed)
    W, H = 1100, 1400
    img = _fond(W, H, rng)
    x = np.linspace(-1, 1, 520)
    shade = (200 - 90 * x ** 2)[None, :] * np.ones((900, 1))
    tank = Image.fromarray(np.clip(np.stack([shade * 0.75, shade * 0.78, shade * 0.85], -1)
                                   + rng.normal(0, 4, (900, 520, 3)), 0, 255).astype("uint8"))
    d = ImageDraw.Draw(tank)
    d.rectangle((150, 300, 370, 420), fill=(240, 240, 235), outline=(40, 40, 40), width=3)
    d.text((165, 315), "SÉPARATEUR", font=_f(FONTB, 26), fill=(20, 20, 20))
    d.text((165, 355), modele, font=_f(FONT, 26), fill=(20, 20, 20))
    d.rectangle((215, 560, 305, 760), fill=(240, 230, 190), outline=(40, 40, 40), width=3)
    d.rectangle((222, 680, 298, 752), fill=(205, 140, 30))
    d.text((180, 770), "niveau huile", font=_f(FONT, 22), fill=(20, 20, 20))
    img.paste(tank, (290, 220))
    dd = ImageDraw.Draw(img)
    dd.rectangle((530, 1120, 570, 1300), fill=(60, 60, 60))
    dd.ellipse((480, 1160, 620, 1220), fill=(200, 40, 40))
    dd.text((630, 1170), "V-P1 purge", font=_f(FONTB, 30), fill=(20, 20, 20))
    img = _perspective(img, rng, perspective)
    img = _finition(img, rng, lumiere, flou)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=85)
