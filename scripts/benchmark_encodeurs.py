"""Benchmark des encodeurs d'images : CLIP multilingue (ViT-B/32) vs SigLIP 2 (base, patch16, 224).

Candidats : les 38 éléments visuels réellement indexés (figures, photos, pages scannées), relus dans MinIO.
Deux tâches :
  - texte français -> image : 13 descriptions de figures/photos, avec les éléments attendus ;
  - photo -> image : les 7 photos de requête de eval/photos/ (nouvelles prises de vue des équipements).
Mesures : Succès@5, MRR@10, temps d'encodage par image, temps par requête texte, pic mémoire GPU.

    python scripts/benchmark_encodeurs.py
Sorties : eval/benchmark_encodeurs.json et lignes « Encodeur image » de eval/benchmark_outils.csv.
"""
from __future__ import annotations

import gc
import io
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image  # noqa: E402

from scripts.benchmark_commun import ecrire_lignes  # noqa: E402
from src import config  # noqa: E402
from src.indexation.encodeurs import creer_encodeur_image  # noqa: E402
from src.stockage.depot import DepotPgMinio, cle_page  # noqa: E402

PANNEAUX_POMPE = ["photo_panneau_pompe_a__p1__photo", "photo_panneau_pompe_b__p1__photo",
                  "manuel_pompe_a__p8__figure_8_1", "manuel_pompe_b__p8__figure_8_1"]
PANNEAUX_COMP = ["photo_panneau_comp_a__p1__photo", "photo_panneau_comp_b__p1__photo",
                 "manuel_compresseur_a__p7__figure_7_1", "manuel_compresseur_b__p7__figure_7_1"]
SEPARATEUR = ["photo_separateur_comp_b__p1__photo", "proc_purge_separateur_b__p2__figure_2_1"]

REQUETES_TEXTE = {
    "vue éclatée d'une pompe centrifuge avec repères numérotés": [
        "manuel_pompe_a__p4__figure_4_1", "manuel_pompe_b__p4__figure_4_1", "proc_vidange_a_v2__p2__figure_2_1"],
    "courbe hauteur-débit et rendement d'une pompe": ["manuel_pompe_a__p5__figure_5_1", "manuel_pompe_b__p5__figure_5_1"],
    "panneau de commande de pompe avec voyants et afficheur": PANNEAUX_POMPE,
    "régulateur de compresseur avec trois voyants": PANNEAUX_COMP,
    "spectre vibratoire avec des pics de fréquence": ["guide_diagnostic_vibrations__p2__figure_2_1"],
    "schéma électrique d'armoire avec disjoncteur et contacteur": [
        "schema_electrique_pompe_b__p1__figure_1_1", "schema_electrique_compresseur_a__p1__figure_1_1"],
    "schéma hydraulique d'une station de relevage avec bâche et vannes": ["schema_hydraulique_pompe_a__p1__figure_1_1"],
    "coupe d'une garniture mécanique": ["proc_garniture_mecanique__p2__figure_2_1", "manual_pump_seal_en__p2__figure_2_1"],
    "mesure de l'alignement d'un accouplement au comparateur": ["proc_alignement_accouplement__p2__figure_2_1"],
    "réservoir séparateur avec vanne de purge": SEPARATEUR,
    "circuit air-huile d'un compresseur à vis": [
        "manuel_compresseur_a__p4__figure_4_1", "manuel_compresseur_b__p4__figure_4_1",
        "schema_circuit_air_huile_b__p1__figure_1_1"],
    "graphique de tendance des mesures relevées lors des interventions": [
        "historique_pompe_a__p2__figure_2_1", "historique_pompe_b__p2__figure_2_1",
        "historique_comp_a__p2__figure_2_1", "historique_comp_b__p2__figure_2_1"],
    "photo d'une plaque signalétique métallique": ["photo_plaque_pompe_a__p1__photo"],
}
REQUETES_PHOTO = {
    "q_pompe_a_orange.jpg": PANNEAUX_POMPE, "q_pompe_b_rouge.jpg": PANNEAUX_POMPE,
    "q_comp_a_orange_fixe.jpg": PANNEAUX_COMP, "q_comp_b_orange_temp.jpg": PANNEAUX_COMP,
    "q_voyant_orange_gros_plan.jpg": PANNEAUX_COMP, "q_separateur.jpg": SEPARATEUR,
    "q_plaque_pompe_a.jpg": ["photo_plaque_pompe_a__p1__photo"],
}
OUTILS = {
    "clip-multilingue": dict(outil="CLIP multilingue (sentence-transformers)", version="sentence-transformers 6.3.0",
                             modele="clip-ViT-B-32-multilingual-v1 (texte) + clip-ViT-B-32 (image), dim 512",
                             licence="Apache-2.0 (encodeur texte) ; MIT (poids CLIP OpenAI)"),
    "siglip2": dict(outil="SigLIP 2", version="transformers 5.25.1",
                    modele="google/siglip2-base-patch16-224, dim 768", licence="Apache-2.0"),
}


def candidats() -> tuple[list[str], list[Image.Image]]:
    d = DepotPgMinio(config.PG_DSN, config.MINIO_ENDPOINT, config.MINIO_ACCESS_KEY, config.MINIO_SECRET_KEY,
                     config.MINIO_BUCKET)
    c = d.pg.cursor()
    c.execute("select element_id, document_id, page, image_key from elements "
              "where type_element in ('figure', 'photo', 'page') order by element_id")
    ids, imgs = [], []
    for eid, did, page, key in c.fetchall():
        data = d.lire_objet(key) if key else d.lire_objet(cle_page(did, page))
        ids.append(eid); imgs.append(Image.open(io.BytesIO(data)).convert("RGB"))
    return ids, imgs


def scores(classement: list[str], attendus: list[str]) -> tuple[int, float]:
    rang = next((i for i, e in enumerate(classement[:10], start=1) if e in attendus), None)
    return int(bool(rang and rang <= 5)), (1 / rang if rang else 0.0)


def mesurer(nom: str, ids, imgs) -> dict:
    gc.collect(); torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    enc = creer_encodeur_image(nom, config.DEVICE)
    chargement = time.perf_counter() - t0
    enc.encoder_images(imgs[:2]); enc.encoder_textes(["échauffement"])
    t0 = time.perf_counter()
    V = enc.encoder_images(imgs)
    t_img = (time.perf_counter() - t0) / len(imgs)
    res = {"encodeur": nom, "candidats": len(ids), "chargement_s": round(chargement, 1)}
    t_txt = []
    for tache, requetes in (("texte_fr", REQUETES_TEXTE), ("photo", REQUETES_PHOTO)):
        s5 = rr = 0.0
        detail = {}
        for q, attendus in requetes.items():
            t0 = time.perf_counter()
            qv = (enc.encoder_textes([q]) if tache == "texte_fr"
                  else enc.encoder_images([Image.open(ROOT / "eval" / "photos" / q).convert("RGB")]))[0]
            if tache == "texte_fr":
                t_txt.append(time.perf_counter() - t0)
            classement = [ids[i] for i in np.argsort(-(V @ qv))]
            a, b = scores(classement, attendus)
            s5 += a; rr += b
            detail[q] = classement[:3]
        res[tache] = {"succes@5": round(s5 / len(requetes), 3), "mrr@10": round(rr / len(requetes), 3),
                      "top3": detail}
    res.update(temps_image_ms=round(t_img * 1000, 1), temps_requete_texte_ms=round(np.mean(t_txt) * 1000, 1),
               gpu_pic_mo=round(torch.cuda.max_memory_allocated() / 2**20))
    del enc
    return res


def main():
    ids, imgs = candidats()
    resultats = [mesurer(n, ids, imgs) for n in ("clip-multilingue", "siglip2")]
    (ROOT / "eval" / "benchmark_encodeurs.json").write_text(json.dumps(resultats, indent=2, ensure_ascii=False),
                                                            encoding="utf-8")
    note = lambda r: r["texte_fr"]["mrr@10"] + r["photo"]["mrr@10"]   # noqa: E731
    meilleur = max(resultats, key=note)["encodeur"]
    lignes = []
    for r in resultats:
        o = OUTILS[r["encodeur"]]
        lignes.append({
            "categorie": "Encodeur image", "outil": o["outil"], "version": o["version"], "modele": o["modele"],
            "jeu_de_test": f"{r['candidats']} éléments visuels indexés ; 13 requêtes texte FR ; 7 photos de requête",
            "qualite": (f"texte FR->image : Succès@5 {r['texte_fr']['succes@5']:.0%}, MRR@10 {r['texte_fr']['mrr@10']:.2f} ; "
                        f"photo->image : Succès@5 {r['photo']['succes@5']:.0%}, MRR@10 {r['photo']['mrr@10']:.2f}"),
            "temps": f"{r['temps_image_ms']:.0f} ms/image ; {r['temps_requete_texte_ms']:.0f} ms/requête texte",
            "memoire": f"GPU pic {r['gpu_pic_mo']} Mo (fp32)",
            "licence": o["licence"],
            "decision": "retenu" if r["encodeur"] == meilleur else "écarté",
        })
    ecrire_lignes("Encodeur image", lignes)
    print(json.dumps(resultats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
