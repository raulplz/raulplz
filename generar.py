"""Genera los gráficos del perfil en estilo ZERØ Dot (halftone / TTY), la familia de ZerØLayer 0.6:
negro puro, el Ø en trama de puntos, letra de píxel y bordes de 1 px.

  assets/banner.svg            cabecera: el Ø en puntos y un «whoami» de terminal
  assets/avatar.svg / .png     foto de perfil (1024 px, para subirla a GitHub a mano)
  assets/p-<proyecto>.svg      una tarjeta por proyecto

La letra es Departure Mono (Helena Zhang, SIL OFL 1.1; licencia en assets/fuente/). Se mete
dentro de cada SVG, reducida a los caracteres que usa, porque GitHub muestra los SVG como
imágenes y no deja cargar fuentes de fuera. Se dibuja a múltiplos de 11 px, su rejilla.

Uso: uv run --with fonttools --with brotli generar.py
"""

import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

AQUI = Path(__file__).parent
OUT = AQUI / "assets"
TINTA, TENUE, BORDE, FONDO = "#f2f2f2", "#8a8a8a", "#3a3a3a", "#000000"
FUENTE = os.path.expanduser("~/.local/share/fonts/DepartureMono/DepartureMonoNerdFontMono-Regular.otf")

_rejilla = json.loads((OUT / "zero-dots.json").read_text())["rejilla"]
COLS, FILAS = len(_rejilla[0]), len(_rejilla)
R_GRANDE, R_PEQUENO = 0.303, 0.161
AVANCE = 7 / 11  # ancho de cada carácter de Departure Mono, en cuerpos


def ancho(t, size):
    return len(t) * size * AVANCE


def puntos():
    for f, fila in enumerate(_rejilla):
        for c, ch in enumerate(fila):
            if ch in "Oo":
                yield c, f, R_GRANDE if ch == "O" else R_PEQUENO


def fuente_css(texto):
    """@font-face con Departure Mono reducida a los caracteres de `texto`, en WOFF2 y base64."""
    if not os.path.exists(FUENTE):
        sys.exit(f"Falta la fuente: {FUENTE}")
    f = TTFont(FUENTE)
    op = subset.Options()
    op.flavor, op.layout_features, op.name_IDs, op.notdef_outline = "woff2", [], [0, 1, 2], True
    s = subset.Subsetter(op)
    s.populate(text="".join(sorted(set(texto + " "))))
    s.subset(f)
    b = io.BytesIO()
    f.flavor = "woff2"
    f.save(b)
    datos = base64.b64encode(b.getvalue()).decode()
    return f"@font-face{{font-family:D;src:url(data:font/woff2;base64,{datos}) format('woff2')}}"


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def ø(x0, y0, alto, color=TINTA, animado=False):
    """El Ø de puntos con `alto` px de alto, arriba a la izquierda en (x0, y0)."""
    paso = alto / FILAS
    out = []
    for c, f, r in puntos():
        cx, cy = x0 + (c + 0.5) * paso, y0 + (f + 0.5) * paso
        extra = ""
        if animado:  # se enciende en diagonal, de abajo a la izquierda hacia arriba a la derecha
            extra = f' style="animation-delay:{(c + (FILAS - f)) * 0.022:.3f}s"'
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * paso:.2f}"{extra}/>')
    clase = ' class="enc"' if animado else ""
    return f'<g fill="{color}"{clase}>{"".join(out)}</g>'


def trama(x0, y0, w, h, paso, hacia="derecha"):
    """Campo halftone: puntos que crecen hacia un lado, como el degradado de un fondo ZERØ Dot."""
    out = []
    cols, filas = int(w // paso), int(h // paso)
    for i in range(cols):
        t = i / max(1, cols - 1)
        t = t if hacia == "derecha" else 1 - t
        r = paso * 0.42 * t ** 1.6
        if r < 0.45:
            continue
        for j in range(filas):
            out.append(f'<circle cx="{x0 + (i + 0.5) * paso:.1f}" cy="{y0 + (j + 0.5) * paso:.1f}" r="{r:.2f}"/>')
    return f'<g fill="{BORDE}">{"".join(out)}</g>'


def texto(x, y, t, size=22, color=TINTA, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}"{extra}>{esc(t)}</text>'


def caja(x, y, w, h, titulo=None, size=22):
    """Caja TTY de 1 px; el título corta el borde de arriba, como en la vista previa del tema."""
    r = f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" fill="none" stroke="{TINTA}" stroke-width="1"/>'
    if titulo:
        r += f'<rect x="{x + size}" y="{y - 2}" width="{ancho(" " + titulo + " ", size)}" height="5" fill="{FONDO}"/>'
        r += texto(x + size, y + size * 0.36, " " + titulo + " ", size)
    return r


def svg(w, h, cuerpo, css_extra=""):
    usados = "".join(re.findall(r">([^<]+)</text>", cuerpo))
    usados = usados.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    css = fuente_css(usados) + "text{font-family:D,monospace;white-space:pre}" + css_extra
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<style>{css}</style><rect width="{w}" height="{h}" fill="{FONDO}"/>{cuerpo}</svg>\n')


# ───────────────────────────────────────── banner ─────────────────────────────────────────
PIE = " ZERØ Dot "


def banner():
    W, H = 1280, 330
    alto = 242
    paso = alto / FILAS
    ancho_ø = paso * COLS
    xø, yø = 104, (H - alto) / 2
    x = 104 + ancho_ø + 92
    lineas = [
        texto(x, 92, "~ $ whoami", 22, TENUE),
        texto(x, 152, "raúl plaza", 44),
        texto(x, 202, "> computer science · data science · ai", 22),
        texto(x, 236, "> linux, agentes de ia y homelab", 22),
        texto(x, 276, "~ $ ", 22, TENUE) + '<rect class="cur" x="%d" y="259" width="14" height="22" fill="%s"/>' % (x + ancho("~ $ ", 22), TINTA),
    ]
    cuerpo = (trama(W - 420, 24, 396, H - 48, 11) + caja(24, 24, W - 48, H - 48, "raulplz", 22)
              + ø(xø, yø, alto, animado=True) + "".join(lineas)
              + f'<rect x="{W - 46 - ancho(PIE, 22)}" y="{H - 27}" width="{ancho(PIE, 22)}" height="5" fill="{FONDO}"/>'
              + texto(W - 46 - ancho(PIE, 22), H - 24 + 8, PIE, 22, TENUE))
    css = ("@keyframes e{from{opacity:0}to{opacity:1}}"
           ".enc circle{animation:e .5s steps(2,end) both}"
           "@keyframes p{50%{opacity:0}}.cur{animation:p 1.1s steps(1,end) infinite}"
           "@media (prefers-reduced-motion:reduce){.enc circle,.cur{animation:none}}")
    (OUT / "banner.svg").write_text(svg(W, H, cuerpo, css))


# ───────────────────────────────────────── avatar ─────────────────────────────────────────
def avatar():
    S = 512
    alto = 300  # cabe dentro del círculo con el que GitHub recorta la foto
    paso = alto / FILAS
    cuerpo = ø((S - paso * COLS) / 2, (S - alto) / 2, alto)
    (OUT / "avatar.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" viewBox="0 0 {S} {S}">'
        f'<rect width="{S}" height="{S}" fill="{FONDO}"/>{cuerpo}</svg>\n')
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", "1024", str(OUT / "avatar.svg"), "-o", str(OUT / "avatar.png")], check=True)
    else:
        print("aviso: sin rsvg-convert no se regenera assets/avatar.png")


# ───────────────────────────────────── tarjetas de proyecto ─────────────────────────────────────
PROYECTOS = {
    "zerolayer": ("ZerØLayer", "omarchy", [
        "Mi estética para Omarchy, en módulos",
        "reversibles: temas, Hyprland, GTK,",
        "pantalla de arranque y escritorio.",
    ], "curl … | bash  ·  zerolayer uninstall"),
    "zeroagents": ("ZeroAgents", "rust · python", [
        "Panel de agentes de IA en local, en",
        "la terminal o en una app de escritorio",
        "(Tauri 2 + Leptos) sobre los mismos datos.",
    ], "en desarrollo"),
    "cajon": ("en el cajón", "ideas", [
        "Un homelab que se apaga al acabar,",
        "homebrew para consolas portátiles y",
        "un sistema propio, ZeroOS, algún día.",
    ], "sin prisa"),
    "zerostudy": ("ZeroStudy", "rust · pwa", [
        "App de estudio sobre tus apuntes en",
        "Markdown: repaso espaciado, atlas de",
        "conceptos y plazos. También como PWA.",
    ], "tauri 2 · leptos"),
}


def tarjeta(clave, nombre, etiqueta, lineas, pie):
    W, H = 720, 276
    for l in lineas:
        assert ancho(l, 22) <= W - 72, f"línea demasiado larga en {clave}: {l}"
    cuerpo = caja(12, 12, W - 24, H - 24)
    cuerpo += ø(36, 36, 48)
    cuerpo += texto(36 + 48 * COLS / FILAS + 18, 74, nombre, 33)
    cuerpo += texto(W - 36 - ancho(etiqueta, 22), 74, etiqueta, 22, TENUE)
    for i, l in enumerate(lineas):
        cuerpo += texto(36, 130 + i * 30, l, 22)
    cuerpo += texto(36, H - 36, "> " + pie, 22, TENUE)
    (OUT / f"p-{clave}.svg").write_text(svg(W, H, cuerpo))


def main():
    OUT.mkdir(exist_ok=True)
    banner()
    avatar()
    for clave, datos in PROYECTOS.items():
        tarjeta(clave, *datos)
    for p in sorted(OUT.glob("*.svg")):
        print(f"{p.relative_to(AQUI)}  {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
