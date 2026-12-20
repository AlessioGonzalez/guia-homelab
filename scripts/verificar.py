#!/usr/bin/env python3
"""Comprueba la guía sin ejecutar ninguno de sus comandos.

- Los id no se repiten y cada enlace interno (#algo) apunta a un id que existe.
- Cada bloque de comandos pasa `bash -n` (solo análisis de sintaxis).
- Cada bloque que empieza por `services:` es YAML válido (si PyYAML está instalado).
- Las imágenes de Docker llevan versión fija (nunca `latest` ni sin etiqueta).

Uso: python3 scripts/verificar.py
"""
import html
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
GUIA = RAIZ / "guia-homelab.html"


class Lector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.enlaces, self.bloques = [], [], []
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

    def handle_endtag(self, tag):
        if tag == "pre" and self._en_pre:
            self._en_pre = False
            self.bloques.append("".join(self._texto))

    def handle_data(self, data):
        if self._en_pre:
            self._texto.append(data)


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

    for e in errores:
        print("ERROR:", e)
    print(f"{len(lector.bloques)} bloques, {len(lector.ids)} id, {len(lector.enlaces)} enlaces internos")
    print("OK" if not errores else f"{len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
