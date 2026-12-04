"""Convertit un rapport Markdown (avec blocs ```mermaid) en PDF via Chromium (Playwright).

    python scripts/construire_rapport.py docs/rapports/rapport_L1.md sortie.pdf

Les blocs mermaid sont rendus par mermaid.js ; leur source est aussi enregistrée dans
docs/diagrammes/<nom>.mmd (nom donné par une première ligne « %% nom: xxx »).
"""
from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

import fitz
import markdown

ROOT = Path(__file__).resolve().parents[1]

CSS = """
@page { size: A4; margin: 18mm 17mm 18mm 17mm;
  @bottom-right { content: "Page " counter(page) " / " counter(pages); font: 8pt Calibri, Arial; color: #666; }
  @bottom-left { content: "%(pied)s"; font: 8pt Calibri, Arial; color: #666; } }
@page :first { @bottom-right { content: none; } @bottom-left { content: none; } }
body { font-family: Calibri, Arial, sans-serif; font-size: 10.5pt; line-height: 1.38; color: #1d1d1d; }
h1 { color: #1F3A5F; font-size: 17pt; border-bottom: 2px solid #1F3A5F; padding-bottom: 3px; margin-top: 18px; }
h2 { color: #1F3A5F; font-size: 13pt; margin: 14px 0 5px; }
h3 { font-size: 11pt; margin: 10px 0 4px; color: #2b4a73; }
p { margin: 4px 0 6px; text-align: justify; }
table { border-collapse: collapse; width: 100%%; margin: 6px 0 10px; font-size: 8.8pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th { background: #DCE6F2; text-align: left; }
th, td { border: 1px solid #9aa8b6; padding: 3px 5px; vertical-align: top; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #f3f5f8; padding: 0 2px; }
pre { background: #f3f5f8; padding: 6px; font-size: 8.3pt; white-space: pre-wrap; }
pre.mermaid { background: none; text-align: center; page-break-inside: avoid; }
pre.mermaid p, pre.mermaid div, pre.mermaid span { text-align: center !important; }
.cover { height: 245mm; display: flex; flex-direction: column; justify-content: center; text-align: center; }
.cover h1 { border: none; font-size: 26pt; }
.cover .sub { font-size: 14pt; color: #333; } .cover table { width: 70%%; margin: 25px auto; font-size: 10.5pt; }
.pb { page-break-before: always; }
.cap { text-align: center; font-style: italic; font-size: 9pt; color: #444; margin-top: -2px; }
blockquote { border-left: 3px solid #1F3A5F; margin: 6px 0; padding: 2px 10px; background: #f6f8fb; }
ul, ol { margin: 3px 0 6px; padding-left: 22px; } li { margin: 1px 0; }
img { display: block; margin: 6px auto 2px; max-width: 100%%; max-height: 150mm; border: 1px solid #c8d0da;
  page-break-inside: avoid; }
"""

HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>%(titre)s</title>
<style>%(css)s</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"></script>
<script>mermaid.initialize({startOnLoad:true, theme:'neutral', securityLevel:'loose', themeVariables:{fontSize:'17px'},
 flowchart:{htmlLabels:true, useMaxWidth:true}, sequence:{useMaxWidth:true}, fontFamily:'Calibri, Arial'});</script>
</head><body>%(corps)s</body></html>"""


def convertir(md_path: Path, pdf_path: Path, pied: str, diagrammes: Path | None = None) -> int:
    texte = md_path.read_text(encoding="utf-8")
    blocs = []

    def _mermaid(m):
        src = m.group(1).strip()
        nom = re.match(r"%%\s*nom:\s*(\S+)", src)
        if diagrammes and nom:
            diagrammes.mkdir(parents=True, exist_ok=True)
            (diagrammes / f"{nom.group(1)}.mmd").write_text(src + "\n", encoding="utf-8")
        blocs.append(src)
        return f"\n\nMERMAIDBLOC{len(blocs) - 1}\n\n"

    texte = re.sub(r"```mermaid\n(.*?)```", _mermaid, texte, flags=re.S)
    corps = markdown.markdown(texte, extensions=["tables", "fenced_code", "md_in_html", "sane_lists"])
    for i, src in enumerate(blocs):
        corps = corps.replace(f"<p>MERMAIDBLOC{i}</p>", f'<pre class="mermaid">{src}</pre>')
    titre = re.search(r"^# (.+)$", texte, re.M)
    html = HTML % {"titre": titre.group(1) if titre else "Rapport", "css": CSS % {"pied": pied}, "corps": corps}
    tmp = Path(tempfile.mkdtemp()) / "rapport.html"
    tmp.write_text(html, encoding="utf-8")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        page = nav.new_page()
        page.goto(tmp.as_uri(), wait_until="networkidle")
        if blocs:  # attendre que mermaid ait remplacé chaque bloc par un SVG
            page.wait_for_function("document.querySelectorAll('pre.mermaid svg').length === "
                                   f"{len(blocs)}", timeout=60000)
        page.pdf(path=str(pdf_path.resolve()), format="A4", print_background=True, prefer_css_page_size=True)
        nav.close()
    with fitz.open(pdf_path) as d:
        return d.page_count


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("markdown"); ap.add_argument("pdf")
    ap.add_argument("--pied", default="MaintiDoc – EMSI 2026")
    ap.add_argument("--diagrammes", default=str(ROOT / "docs" / "diagrammes"))
    a = ap.parse_args()
    n = convertir(Path(a.markdown), Path(a.pdf), a.pied, Path(a.diagrammes))
    print(f"{a.pdf} : {n} pages")
    sys.exit(0)
