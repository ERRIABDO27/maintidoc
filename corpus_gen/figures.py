"""Figures techniques dessinées avec matplotlib (schémas, panneaux, courbes).

Chaque fonction renvoie un « dessinateur » : un callable(path) qui enregistre un PNG.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

LED = {"vert": "#2ECC40", "orange": "#FF8C00", "rouge": "#E3242B", "off": "#555555", "bleu": "#2E86DE"}


def _save(fig, path: Path):
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _box(ax, x, y, w, h, txt, fc="#EEF3F8", fs=8, ec="#1F3A5F"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, wrap=True)


def _arrow(ax, x1, y1, x2, y2, txt=None, color="#1F3A5F", ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, color=color, lw=1.4,
                                 linestyle=ls))
    if txt:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, txt, ha="center", fontsize=7, color=color)


def panneau(marque: str, modele: str, voyants: list[tuple[str, str, str]], afficheur: str):
    """voyants : liste (repère, couleur allumée ou 'off', libellé)."""
    def draw(path):
        fig, ax = plt.subplots(figsize=(7, 3.6))
        ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
        ax.add_patch(FancyBboxPatch((0.2, 0.2), 9.6, 4.6, boxstyle="round,pad=0.05", fc="#C9CED3", ec="#333", lw=2))
        ax.text(0.6, 4.3, f"{marque}  {modele}", fontsize=12, weight="bold", color="#1F3A5F")
        ax.add_patch(Rectangle((5.6, 3.3), 3.8, 1.1, fc="#1C2B1C", ec="#111"))
        ax.text(7.5, 3.85, afficheur, color="#7CFC00", fontsize=13, family="monospace", ha="center", va="center")
        for i, (rep, coul, lib) in enumerate(voyants):
            x = 1.2 + i * 2.1
            ax.add_patch(Circle((x, 2.2), 0.45, fc=LED.get(coul, coul), ec="#222", lw=1.5))
            ax.text(x, 1.45, rep, ha="center", fontsize=9, weight="bold")
            ax.text(x, 0.95, lib, ha="center", fontsize=7, wrap=True)
        ax.add_patch(Circle((8.6, 1.6), 0.7, fc="#D32F2F", ec="#222", lw=2))
        ax.text(8.6, 0.65, "ARRÊT D'URGENCE", ha="center", fontsize=6.5, weight="bold")
        _save(fig, path)
    return draw


def vue_eclatee_pompe(modele: str, reperes: list[str]):
    def draw(path):
        fig, ax = plt.subplots(figsize=(8, 3.4))
        ax.set_xlim(0, 16); ax.set_ylim(0, 6); ax.axis("off")
        ax.add_patch(Circle((2.2, 3), 1.7, fc="#B0BEC5", ec="#263238", lw=1.5))          # volute
        ax.add_patch(Circle((2.2, 3), 0.9, fc="#78909C", ec="#263238"))                   # roue
        ax.add_patch(Rectangle((4.6, 2.2), 1.0, 1.6, fc="#90A4AE", ec="#263238"))          # garniture
        ax.add_patch(Rectangle((6.3, 1.9), 2.4, 2.2, fc="#CFD8DC", ec="#263238"))          # palier
        ax.add_patch(Rectangle((3.9, 2.85), 8.6, 0.3, fc="#455A64", ec="#263238"))         # arbre
        ax.add_patch(Rectangle((9.4, 2.3), 0.8, 1.4, fc="#FFB300", ec="#263238"))          # accouplement
        ax.add_patch(Rectangle((11.0, 1.4), 4.2, 3.2, fc="#546E7A", ec="#263238"))         # moteur
        pos = [(2.2, 4.9), (2.2, 3.0), (5.1, 4.1), (7.5, 4.4), (7.5, 1.0), (9.8, 4.0), (13.1, 4.9), (7.0, 2.0)]
        ax.add_patch(Rectangle((7.35, 1.6), 0.3, 0.3, fc="#37474F", ec="black"))          # bouchon sous le palier
        for (x, y), lab in zip(pos, reperes):
            num = lab.split(" ")[0]
            ax.add_patch(Circle((x, y + 0.45), 0.28, fc="white", ec="#C62828", lw=1.3))
            ax.text(x, y + 0.45, num, ha="center", va="center", fontsize=8, color="#C62828", weight="bold")
        ax.text(0.2, 0.3, "Repères : " + " ; ".join(reperes), fontsize=6.8, wrap=True)
        ax.text(0.2, 5.6, modele, fontsize=10, weight="bold")
        _save(fig, path)
    return draw


def courbe_hq(qn: float, hn: float, modele: str):
    def draw(path):
        q = np.linspace(0, 1.4 * qn, 60)
        h = hn * (1.25 - 0.25 * (q / qn) ** 2)
        eta = 78 * (2 * (q / qn) - (q / qn) ** 2)
        fig, ax = plt.subplots(figsize=(7, 3.4))
        ax.plot(q, h, color="#1F3A5F", lw=2, label="HMT (m)")
        ax.axvline(qn, color="grey", ls="--", lw=1)
        ax.scatter([qn], [hn], color="#C62828", zorder=3)
        ax.annotate(f"Point nominal\n{qn:.0f} m³/h – {hn:.0f} m", (qn, hn), (qn * 0.45, hn * 0.7), fontsize=8,
                    arrowprops=dict(arrowstyle="->"))
        ax.set_xlabel("Débit Q (m³/h)"); ax.set_ylabel("Hauteur manométrique (m)")
        ax2 = ax.twinx(); ax2.plot(q, eta, color="#2E7D32", lw=1.5, ls="-.", label="Rendement (%)")
        ax2.set_ylabel("Rendement (%)"); ax2.set_ylim(0, 100)
        ax.set_title(f"Courbe caractéristique {modele} (2900 tr/min, eau à 20 °C)", fontsize=9)
        ax.grid(alpha=0.3)
        _save(fig, path)
    return draw


def schema_hydraulique(equipement: str, pmax: float):
    def draw(path):
        fig, ax = plt.subplots(figsize=(8, 3.6))
        ax.set_xlim(0, 16); ax.set_ylim(0, 7); ax.axis("off")
        ax.add_patch(Rectangle((0.3, 0.6), 2.4, 3.2, fc="#BBDEFB", ec="#0D47A1", lw=1.5))
        ax.text(1.5, 2.2, "Bâche\nT-100\nLSL-100", ha="center", fontsize=8)
        ax.plot([2.7, 6.0], [3.0, 3.0], color="#0D47A1", lw=2.5)
        ax.add_patch(Polygon([[3.8, 2.7], [3.8, 3.3], [4.4, 3.0]], fc="white", ec="black"))
        ax.add_patch(Polygon([[5.0, 2.7], [5.0, 3.3], [4.4, 3.0]], fc="white", ec="black"))
        ax.text(4.4, 3.5, "V-101\n(aspiration)", ha="center", fontsize=7)
        ax.add_patch(Circle((6.8, 3.0), 0.8, fc="white", ec="black", lw=1.5))
        ax.add_patch(Polygon([[6.3, 3.5], [7.5, 3.0], [6.3, 2.5]], fc="#E0E0E0", ec="black"))
        ax.text(6.8, 1.7, equipement, ha="center", fontsize=8, weight="bold")
        ax.plot([7.6, 15.5], [3.0, 3.0], color="#0D47A1", lw=2.5)
        ax.add_patch(Polygon([[9.0, 2.7], [9.0, 3.3], [9.6, 3.0]], fc="black", ec="black"))
        ax.text(9.3, 2.2, "Clapet\nCA-102", ha="center", fontsize=7)
        ax.add_patch(Polygon([[11.0, 2.7], [11.0, 3.3], [11.6, 3.0]], fc="white", ec="black"))
        ax.add_patch(Polygon([[12.2, 2.7], [12.2, 3.3], [11.6, 3.0]], fc="white", ec="black"))
        ax.text(11.6, 2.2, "V-103\n(refoulement)", ha="center", fontsize=7)
        for x, tag in [(5.6, "PI-101"), (8.3, "PT-102"), (13.2, "FT-104")]:
            ax.plot([x, x], [3.0, 4.6], color="black", lw=1)
            ax.add_patch(Circle((x, 5.0), 0.45, fc="white", ec="black"))
            ax.text(x, 5.0, tag, ha="center", va="center", fontsize=6)
        ax.add_patch(Circle((7.6, 5.0), 0.45, fc="white", ec="black"))
        ax.text(7.6, 5.0, "TT-103", ha="center", va="center", fontsize=6)
        ax.text(8.3, 6.0, f"PT-102 : alarme P-01 si P > {pmax:g} bar", fontsize=7.5, color="#C62828")
        ax.text(15.6, 3.25, "vers réseau", fontsize=7)
        _save(fig, path)
    return draw


def schema_electrique(titre: str, puissance: str):
    def draw(path):
        fig, ax = plt.subplots(figsize=(8, 3.6))
        ax.set_xlim(0, 16); ax.set_ylim(0, 7); ax.axis("off")
        _box(ax, 0.3, 4.6, 2.4, 1.2, "Réseau\n400 V 3~ 50 Hz")
        _box(ax, 3.4, 4.6, 2.2, 1.2, "Q1\nSectionneur\ncadenassable", fc="#FFF3E0")
        _box(ax, 6.3, 4.6, 2.2, 1.2, "F1\nDisjoncteur\nmoteur")
        _box(ax, 9.2, 4.6, 2.4, 1.2, "VAR1\nVariateur", fc="#E8F5E9")
        _box(ax, 12.4, 4.4, 3.0, 1.6, f"M1\nMoteur {puissance}", fc="#ECEFF1")
        for x1, x2 in [(2.7, 3.4), (5.6, 6.3), (8.5, 9.2), (11.6, 12.4)]:
            _arrow(ax, x1, 5.2, x2, 5.2)
        _box(ax, 6.3, 1.2, 3.4, 1.6, "Automate API-1\nentrées PT/TT/LSL\nsorties voyants V1-V3", fc="#F3E5F5")
        _box(ax, 11.0, 1.2, 3.4, 1.6, "Panneau opérateur\nvoyants + afficheur\ncodes d'alarme")
        _arrow(ax, 10.4, 4.6, 8.4, 2.8, "défauts", ls="--")
        _arrow(ax, 9.7, 2.0, 11.0, 2.0)
        _box(ax, 0.6, 1.2, 3.6, 1.6, "AU1\nArrêt d'urgence\n(coupe KM/VAR)", fc="#FFEBEE")
        _arrow(ax, 4.2, 2.0, 6.3, 2.0)
        ax.text(0.3, 6.5, titre, fontsize=9, weight="bold")
        _save(fig, path)
    return draw


def circuit_air_huile(modele: str):
    def draw(path):
        fig, ax = plt.subplots(figsize=(8, 3.8))
        ax.set_xlim(0, 16); ax.set_ylim(0, 7.5); ax.axis("off")
        _box(ax, 0.2, 5.2, 2.2, 1.2, "1 Filtre à air\n(Δp → C-03)", fc="#E3F2FD")
        _box(ax, 3.2, 5.2, 2.4, 1.2, "2 Vanne\nd'admission")
        _box(ax, 6.4, 4.9, 2.6, 1.8, "3 Bloc vis\n(compression)", fc="#ECEFF1")
        _box(ax, 9.8, 4.6, 2.8, 2.2, "4 Réservoir\nséparateur\n(Δp → C-04)", fc="#FFF8E1")
        _box(ax, 13.3, 5.2, 2.4, 1.2, "5 Refroidisseur\nfinal air")
        _box(ax, 9.8, 1.0, 2.8, 1.3, "6 Refroidisseur\nd'huile (TT → C-01)", fc="#FFF3E0")
        _box(ax, 6.4, 1.0, 2.6, 1.3, "7 Filtre à huile\n+ thermostat")
        _box(ax, 13.3, 1.0, 2.4, 1.3, "Sortie air\nréseau 8 bar")
        for a in [(2.4, 5.8, 3.2, 5.8), (5.6, 5.8, 6.4, 5.8), (9.0, 5.8, 9.8, 5.8), (12.6, 5.8, 13.3, 5.8),
                  (14.5, 5.2, 14.5, 2.3)]:
            _arrow(ax, *a, color="#1565C0")
        for a in [(11.2, 4.6, 11.2, 2.3), (9.8, 1.6, 9.0, 1.6), (7.7, 2.3, 7.7, 4.9)]:
            _arrow(ax, *a, color="#E65100")
        ax.text(0.2, 3.4, "Bleu : circuit d'air\nOrange : circuit d'huile", fontsize=8)
        ax.text(0.2, 7.0, f"Circuit air-huile – {modele}", fontsize=9, weight="bold")
        _save(fig, path)
    return draw


def spectre_vibratoire():
    def draw(path):
        f = np.linspace(0, 500, 1000)
        rng = np.random.default_rng(3)
        a = 0.05 + 0.03 * rng.random(f.size)
        for fc, amp in [(48.3, 2.8), (96.6, 1.2), (144.9, 0.4), (171.0, 0.9), (342.0, 0.35)]:
            a += amp * np.exp(-((f - fc) ** 2) / 4)
        fig, ax = plt.subplots(figsize=(7, 3.2))
        ax.plot(f, a, color="#1F3A5F", lw=1)
        for fc, lab in [(48.3, "1×"), (96.6, "2×"), (171.0, "BPFO")]:
            ax.annotate(lab, (fc, a[np.argmin(abs(f - fc))]), (fc + 12, a[np.argmin(abs(f - fc))] + 0.3),
                        fontsize=8, arrowprops=dict(arrowstyle="->"))
        ax.axhline(2.8, color="#E65100", ls="--", lw=1); ax.text(380, 2.9, "Seuil alerte 2,8 mm/s", fontsize=7)
        ax.axhline(4.5, color="#C62828", ls="--", lw=1); ax.text(380, 4.6, "Seuil P-04 4,5 mm/s", fontsize=7)
        ax.set_xlabel("Fréquence (Hz)"); ax.set_ylabel("Vitesse efficace (mm/s)"); ax.set_ylim(0, 5.2)
        ax.grid(alpha=0.3)
        _save(fig, path)
    return draw


def alignement():
    def draw(path):
        fig, ax = plt.subplots(figsize=(7, 2.8))
        ax.set_xlim(0, 14); ax.set_ylim(0, 5); ax.axis("off")
        ax.add_patch(Rectangle((0.5, 2.0), 5.5, 0.6, fc="#90A4AE", ec="black"))
        ax.add_patch(Rectangle((7.0, 2.25), 5.5, 0.6, fc="#B0BEC5", ec="black"))
        ax.add_patch(Rectangle((5.6, 1.5), 0.6, 1.6, fc="#FFB300", ec="black"))
        ax.add_patch(Rectangle((6.8, 1.75), 0.6, 1.6, fc="#FFB300", ec="black"))
        ax.add_patch(Circle((6.5, 4.0), 0.5, fc="white", ec="black")); ax.text(6.5, 4.0, "C", ha="center", va="center")
        ax.plot([6.5, 6.5], [3.5, 3.1], color="black")
        ax.annotate("défaut radial\n(décalage)", (7.0, 2.85), (9.5, 4.2), fontsize=8, arrowprops=dict(arrowstyle="->"))
        ax.text(0.5, 1.2, "Arbre pompe", fontsize=8); ax.text(9.0, 1.4, "Arbre moteur", fontsize=8)
        ax.text(0.5, 0.4, "Tolérances : radial ≤ 0,05 mm ; angulaire ≤ 0,05 mm / 100 mm (comparateur C)", fontsize=8)
        _save(fig, path)
    return draw


def garniture(ref: str):
    def draw(path):
        fig, ax = plt.subplots(figsize=(7, 3.0))
        ax.set_xlim(0, 14); ax.set_ylim(0, 6); ax.axis("off")
        ax.add_patch(Rectangle((0.5, 2.6), 13, 0.8, fc="#455A64", ec="black"))
        parts = [(3.0, "#B0BEC5", "1 Grain fixe (carbure SiC)"), (4.2, "#FFCC80", "2 Grain tournant (carbone)"),
                 (5.4, "#A5D6A7", "3 Joint torique EPDM"), (6.6, "#CE93D8", "4 Ressort"),
                 (7.8, "#90CAF9", "5 Bague d'entraînement")]
        for i, (x, c, lab) in enumerate(parts):
            ax.add_patch(Rectangle((x, 3.4), 1.0, 1.4, fc=c, ec="black"))
            ax.add_patch(Rectangle((x, 1.2), 1.0, 1.4, fc=c, ec="black"))
            ax.text(10.0, 5.3 - i * 0.55, lab, fontsize=7.5)
        ax.text(0.5, 0.4, f"Garniture mécanique {ref} – coupe longitudinale", fontsize=8, weight="bold")
        _save(fig, path)
    return draw


def separateur(modele: str):
    def draw(path):
        fig, ax = plt.subplots(figsize=(5, 4.2))
        ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
        ax.add_patch(FancyBboxPatch((2, 1), 6, 7.5, boxstyle="round,pad=0.2", fc="#ECEFF1", ec="black", lw=1.5))
        ax.add_patch(Rectangle((3.5, 3.5), 3, 4.5, fc="#FFF59D", ec="black", hatch="///"))
        ax.add_patch(Rectangle((2.1, 1.1), 5.8, 1.5, fc="#FFCC80", ec="none"))
        ax.text(5, 1.8, "Huile", ha="center", fontsize=8)
        ax.text(5, 5.7, "Cartouche\nséparatrice\nSEP", ha="center", fontsize=8)
        ax.plot([8.2, 9.5], [7.5, 7.5], color="#1565C0", lw=2); ax.text(8.3, 7.8, "air vers\nrefroidisseur", fontsize=7)
        ax.plot([0.5, 2.0], [4.5, 4.5], color="#E65100", lw=2); ax.text(0.2, 4.8, "mélange\nair-huile", fontsize=7)
        ax.plot([5, 5], [0.0, 1.0], color="black", lw=2); ax.text(5.3, 0.2, "Vanne de purge V-P1", fontsize=7)
        ax.plot([7.0, 9.5], [6.5, 6.5], color="black", lw=1); ax.text(7.2, 6.0, "PDS : Δp séparateur", fontsize=7)
        ax.text(0.2, 9.4, f"Réservoir séparateur – {modele}", fontsize=9, weight="bold")
        _save(fig, path)
    return draw


def tendance(titre: str, dates: list[str], valeurs: list[float], seuil: float, unite: str):
    def draw(path):
        fig, ax = plt.subplots(figsize=(7, 2.8))
        ax.plot(dates, valeurs, marker="o", color="#1F3A5F")
        ax.axhline(seuil, color="#C62828", ls="--"); ax.text(0, seuil + 0.02 * seuil, f"seuil {seuil:g} {unite}", fontsize=7)
        ax.set_title(titre, fontsize=9); ax.set_ylabel(unite); ax.grid(alpha=0.3)
        plt.setp(ax.get_xticklabels(), rotation=30, fontsize=7)
        _save(fig, path)
    return draw
