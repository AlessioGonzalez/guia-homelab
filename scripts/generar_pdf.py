#!/usr/bin/env python3
"""Genera pdf/guia-homelab-manual.pdf a partir de pdf/fuente.html.

Usa Chromium a través de Playwright:
    pip install playwright pypdf && playwright install chromium
    python3 scripts/generar_pdf.py

Si ya tienes un Chromium descargado, puedes indicarlo con la variable CHROMIUM.

Pasos:
1. Imprime el documento entero y busca en qué página cae cada capítulo
   (cada uno lleva una marca invisible §id§).
2. Escribe esos números en el índice e imprime de nuevo: la portada sin pie
   y el resto con «página N de M».
3. Une las dos partes conservando los marcadores del PDF.
"""
import io
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = RAIZ / "pdf" / "fuente.html"
SALIDA = RAIZ / "pdf" / "guia-homelab-manual.pdf"

PIE = (
    '<div style="width:100%;font:7.5pt \'IBM Plex Sans\',Helvetica,sans-serif;color:#4a5d78;'
    'padding:0 17mm;display:flex;justify-content:space-between">'
    "<span>Guía del homelab · Manual completo</span>"
    '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
)


def imprimir(pagina, **extra) -> bytes:
    return pagina.pdf(format="A4", print_background=True, prefer_css_page_size=True,
                      outline=True, tagged=True, **extra)


def paginas_de_capitulos(pdf: bytes) -> dict[str, int]:
    encontradas = {}
    for n, p in enumerate(PdfReader(io.BytesIO(pdf)).pages, 1):
        for marca in re.findall(r"§([\w-]+)§", p.extract_text() or ""):
            encontradas.setdefault(marca, n)
    return encontradas


def main() -> int:
    with sync_playwright() as p:
        ruta = os.environ.get("CHROMIUM")
        navegador = p.chromium.launch(executable_path=ruta) if ruta else p.chromium.launch()
        pagina = navegador.new_page()
        pagina.goto(FUENTE.as_uri(), wait_until="networkidle")
        pagina.evaluate("document.fonts.ready")

        numeros = paginas_de_capitulos(imprimir(pagina))
        faltan = [e for e in pagina.eval_on_selector_all(".pg", "e => e.map(x => x.dataset.for)") if e not in numeros]
        if faltan:
            print("No se encontró la página de:", faltan, file=sys.stderr)
            return 1
        pagina.evaluate("n => document.querySelectorAll('.pg').forEach(e => e.textContent = n[e.dataset.for])", numeros)

        portada = imprimir(pagina, page_ranges="1")
        resto = imprimir(pagina, page_ranges="2-", display_header_footer=True,
                         header_template="<span></span>", footer_template=PIE)
        navegador.close()

    escritor = PdfWriter()
    escritor.append(PdfReader(io.BytesIO(portada)))
    escritor.append(PdfReader(io.BytesIO(resto)), import_outline=True)
    escritor.add_metadata({"/Title": "Guía del homelab · Manual completo",
                           "/Author": "Guía del homelab", "/Subject": "Servidor de casa con Debian: DNS con bloqueo, Cloudflare Tunnel y WireGuard"})
    escritor.page_mode = "/UseOutlines"
    with open(SALIDA, "wb") as f:
        escritor.write(f)
    total = len(PdfReader(SALIDA).pages)
    print(f"{SALIDA.relative_to(RAIZ)}: {total} páginas, {SALIDA.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
