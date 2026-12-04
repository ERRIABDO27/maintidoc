"""Page de test Streamlit de la recherche MaintiDoc.

    streamlit run ui/app.py

Paramètres d'URL facultatifs (captures reproductibles) : ?user=tech_pompes&q=...&photo=q01.jpg&mode=fusion
(photo : nom d'un fichier de eval/photos/).
"""
from __future__ import annotations

import os
from pathlib import Path

import requests
import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parents[1]
API = os.getenv("MAINTIDOC_API", "http://localhost:8000")
USERS = yaml.safe_load((ROOT / "config" / "utilisateurs.yaml").read_text(encoding="utf-8"))["utilisateurs"]
PHOTOS_EVAL = ROOT / "eval" / "photos"

st.set_page_config(page_title="MaintiDoc – recherche", layout="wide")
qp = st.query_params
st.title("MaintiDoc – recherche documentaire multimodale")
st.caption("Livrable 2 : recherche texte + images, fusion RRF, filtrage par groupe d'accès avant la recherche.")

ids = list(USERS)
with st.sidebar:
    user = st.selectbox("Utilisateur (fictif)", ids, index=ids.index(qp.get("user", ids[0])) if qp.get("user") in ids else 0,
                        format_func=lambda u: f"{u} – {USERS[u]['nom']}")
    st.write("Groupes :", ", ".join(USERS[user]["groupes"]))
    mode = st.radio("Configuration", ["fusion", "texte"], index=0 if qp.get("mode", "fusion") == "fusion" else 1,
                    format_func=lambda m: "Texte + images (RRF)" if m == "fusion" else "Texte seul")
    k = st.slider("Nombre de résultats", 1, 10, min(max(int(qp.get("k", 5)), 1), 10))

question = st.text_input("Question", value=qp.get("q", ""))
photo_bytes, photo_nom = None, None
fichier = st.file_uploader("Photo (facultatif)", type=["jpg", "jpeg", "png"])
if fichier is not None:
    photo_bytes, photo_nom = fichier.getvalue(), fichier.name
elif qp.get("photo") and (PHOTOS_EVAL / Path(qp["photo"]).name).exists():
    photo_nom = Path(qp["photo"]).name
    photo_bytes = (PHOTOS_EVAL / photo_nom).read_bytes()
if photo_bytes:
    st.image(photo_bytes, caption=f"Photo jointe : {photo_nom}", width=260)

lancer = st.button("Rechercher", type="primary") or bool(qp.get("q") or qp.get("photo"))
H = {"X-Utilisateur": user}

if lancer and (question.strip() or photo_bytes):
    files = {"photo": (photo_nom, photo_bytes, "image/jpeg")} if photo_bytes else None
    try:
        r = requests.post(f"{API}/search", data={"question": question, "mode": mode, "k": k}, files=files, headers=H,
                          timeout=120)
    except requests.ConnectionError:
        st.error(f"API injoignable ({API}) : lancer « uvicorn src.api.main:app --port 8000 » puis réessayer.")
        st.stop()
    if r.status_code != 200:
        st.error(f"Erreur {r.status_code} : {r.text}")
    else:
        res = r.json()["resultats"]
        if not res:
            st.warning("Aucun document autorisé ne correspond à cette demande. Les documents des autres groupes sont "
                       "exclus avant la recherche : ils ne peuvent pas apparaître ici.")
        for i, x in enumerate(res, start=1):
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(f"**{i}. {x['titre']}** – `{x['document_id']}` – page **{x['page']}** – "
                                f"*{x['type_element']}* – score RRF {x['score']:.4f}")
                    st.caption("Rangs par liste : " + ", ".join(f"{k}={v}" for k, v in x["sources"].items()))
                    st.text(x["extrait"][:350])
                with c2:
                    if x["image_key"] or x["type_element"] in ("figure", "photo", "page"):
                        im = requests.get(f"{API}/elements/{x['element_id']}/image", headers=H, timeout=30)
                        if im.status_code == 200:
                            st.image(im.content, use_container_width=True)

with st.expander("Ouvrir une page de document (contrôle d'accès à l'ouverture)", expanded=bool(qp.get("ouvrir"))):
    cible = st.text_input("document_id", value=qp.get("ouvrir", ""))
    num = st.number_input("page", min_value=1, value=int(qp.get("page", 1)))
    if cible and (st.button("Ouvrir") or qp.get("ouvrir")):
        r = requests.get(f"{API}/documents/{cible}/pages/{int(num)}", headers=H, timeout=30)
        if r.status_code == 200:
            st.image(r.content, width=420)
        else:
            st.error(f"Accès refusé (HTTP {r.status_code}) : {r.json().get('detail')}")
