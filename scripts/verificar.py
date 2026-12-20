#!/usr/bin/env python3
"""Comprueba la guía sin ejecutar ninguno de sus comandos.

- Los id no se repiten y cada enlace interno (#algo) apunta a un id que existe.
- Cada bloque de comandos pasa `bash -n` (solo análisis de sintaxis).
- Cada bloque que empieza por `services:` es YAML válido (si PyYAML está instalado).
- Las imágenes de Docker llevan versión fija (nunca `latest` ni sin etiqueta).
- En index.html, manual.html y pdf/fuente.html: id sin repetir, enlaces #ancla internos,
  enlaces a otros archivos del repo (con su ancla), y que cada src, href de hoja de estilo,
  precarga o descarga y cada url(...) de sitio/sitio.css apunten a un archivo que existe.
  Se ignoran http(s):, mailto: y data:.

Uso: python3 scripts/verificar.py
"""
import html
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

RAIZ = Path(__file__).resolve().parents[1]
GUIA = RAIZ / "guia-homelab.html"
PAGINAS = [RAIZ / "index.html", RAIZ / "manual.html", RAIZ / "pdf" / "fuente.html"]
CSS = RAIZ / "sitio" / "sitio.css"
EXTERNOS = ("http:", "https:", "mailto:", "tel:", "data:", "javascript:", "//")


class Lector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.enlaces, self.bloques = [], [], []
        self.refs = []  # (atributo, valor) que deben apuntar a un archivo o ancla
        self.estilos = []  # texto de <style> y de style="..."
        self._en_style = False
        self._en_pre = False
        self._texto = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and (a.get("href") or "").startswith("#"):
            self.enlaces.append(a["href"][1:])
        if tag == "pre":
            self._en_pre, self._texto = True, []
        rel = (a.get("rel") or "").lower().split()
        if tag == "a" and a.get("href"):
            self.refs.append(("href", a["href"]))
        elif tag == "link" and a.get("href") and (
            {"stylesheet", "preload", "modulepreload", "icon", "apple-touch-icon", "manifest"} & set(rel)
        ):
            self.refs.append(("href", a["href"]))
        for atributo in ("src", "poster", "data-src"):
            if a.get(atributo):
                self.refs.append((atributo, a[atributo]))
        if a.get("srcset"):
            for trozo in a["srcset"].split(","):
                if trozo.strip():
                    self.refs.append(("srcset", trozo.split()[0]))
        if a.get("style"):
            self.estilos.append(a["style"])
        if tag == "style":
            self._en_style = True

    def handle_endtag(self, tag):
        if tag == "style":
            self._en_style = False
        if tag == "pre" and self._en_pre:
            self._en_pre = False
            self.bloques.append("".join(self._texto))

    def handle_data(self, data):
        if self._en_style:
            self.estilos.append(data)
        if self._en_pre:
            self._texto.append(data)


def rel(ruta: Path) -> str:
    return str(ruta.relative_to(RAIZ))


def ids_de(ruta: Path, cache: dict) -> set:
    if ruta not in cache:
        lector = Lector()
        lector.feed(ruta.read_text(encoding="utf-8"))
        cache[ruta] = set(lector.ids)
    return cache[ruta]


def comprobar_ref(origen: Path, valor: str, propios: set, cache: dict, errores: list, donde: str):
    """Comprueba un enlace o recurso relativo: que el archivo exista y, si lleva ancla, que el id exista."""
    valor = html.unescape(valor).strip()
    if not valor or valor.lower().startswith(EXTERNOS):
        return
    partes = urlsplit(valor)
    ancla = unquote(partes.fragment)
    if not partes.path:  # solo #ancla (o solo ?consulta): el mismo archivo
        if ancla and ancla != "top" and ancla not in propios:
            errores.append(f"{rel(origen)}: enlace interno roto: #{ancla}")
        return
    destino = (origen.parent / unquote(partes.path)).resolve()
    if destino.is_dir():
        destino = destino / "index.html"
    if not destino.is_file():
        try:
            nombre = rel(destino)
        except ValueError:
            nombre = str(destino)
        errores.append(f"{rel(origen)}: falta el archivo {nombre} ({donde}: {valor})")
        return
    if ancla and ancla != "top" and destino.suffix == ".html" and ancla not in ids_de(destino, cache):
        errores.append(f"{rel(origen)}: el id #{ancla} no existe en {rel(destino)} ({valor})")


def comprobar_urls_css(texto: str, origen: Path, propios: set, cache: dict, errores: list):
    for u in re.findall(r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)\"']*?))\s*\)", texto):
        valor = next((x for x in u if x), "")
        comprobar_ref(origen, valor, propios, cache, errores, "url()")


def comprobar_paginas(errores: list) -> int:
    """Revisa guía, portada, manual y fuente del PDF. Devuelve cuántos archivos revisó."""
    cache: dict = {}
    revisados = 0
    for ruta in [GUIA, *PAGINAS]:
        if not ruta.is_file():
            errores.append(f"falta el archivo {rel(ruta)}")
            continue
        revisados += 1
        lector = Lector()
        lector.feed(ruta.read_text(encoding="utf-8"))
        propios = set(lector.ids)
        if ruta != GUIA:
            repetidos = {i for i in lector.ids if lector.ids.count(i) > 1}
            if repetidos:
                errores.append(f"{rel(ruta)}: id repetidos: {sorted(repetidos)}")
        for atributo, valor in lector.refs:
            comprobar_ref(ruta, valor, propios, cache, errores, atributo)
        for texto in lector.estilos:
            comprobar_urls_css(texto, ruta, propios, cache, errores)
    if CSS.is_file():
        revisados += 1
        comprobar_urls_css(CSS.read_text(encoding="utf-8"), CSS, set(), cache, errores)
    else:
        errores.append(f"falta el archivo {rel(CSS)}")
    return revisados


def main() -> int:
    lector = Lector()
    lector.feed(GUIA.read_text(encoding="utf-8"))
    errores = []

    repetidos = {i for i in lector.ids if lector.ids.count(i) > 1}
    if repetidos:
        errores.append(f"id repetidos: {sorted(repetidos)}")
    for destino in lector.enlaces:
        if destino not in lector.ids:
            errores.append(f"enlace interno roto: #{destino}")

    yaml = None
    try:
        import yaml  # type: ignore
    except ImportError:
        print("aviso: PyYAML no está instalado, no se comprueba el YAML")

    for n, bloque in enumerate(lector.bloques, 1):
        texto = html.unescape(bloque)
        cabeza = texto.strip().splitlines()[0] if texto.strip() else ""
        if cabeza.startswith("services:"):
            if yaml:
                try:
                    yaml.safe_load(texto)
                except yaml.YAMLError as e:
                    errores.append(f"bloque {n}: YAML no válido: {e}")
            for imagen in re.findall(r"^\s*image:\s*(\S+)", texto, re.M):
                if ":" not in imagen or imagen.endswith(":latest"):
                    errores.append(f"bloque {n}: imagen sin versión fija: {imagen}")
        elif cabeza.startswith(("https://", "http://")):
            continue  # listas de URL, no son comandos
        else:
            r = subprocess.run(["bash", "-n"], input=texto, text=True, capture_output=True)
            if r.returncode:
                errores.append(f"bloque {n} ({cabeza[:40]}…): {r.stderr.strip()}")
            for imagen in re.findall(r"^\s*image:\s*(\S+)", texto, re.M):
                if ":" not in imagen or imagen.endswith(":latest"):
                    errores.append(f"bloque {n}: imagen sin versión fija: {imagen}")

    revisados = comprobar_paginas(errores)

    for e in errores:
        print("ERROR:", e)
    print(f"{revisados} archivos de página/estilo revisados (enlaces, recursos y anclas)")
    print(f"{len(lector.bloques)} bloques, {len(lector.ids)} id, {len(lector.enlaces)} enlaces internos")
    print("OK" if not errores else f"{len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
