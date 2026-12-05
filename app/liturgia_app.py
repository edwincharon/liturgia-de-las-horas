"""
Liturgia de las Horas — aplicación de escritorio.

La app muestra la misma página web que está en GitHub
(edwincharon/liturgia-de-las-horas). Cada vez que se abre, y luego cada
pocos minutos, revisa si hubo cambios en la página; si los hay, descarga
la versión nueva y la recarga sola. Sin internet, abre la última copia
guardada.

Uso:
    pip install -r requirements.txt
    python liturgia_app.py
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

# ---------------------------------------------------------------- ajustes
REPO = "edwincharon/liturgia-de-las-horas"
RAMA = "main"
PAGINA = "index.html"
MINUTOS_ENTRE_REVISIONES = 5
TITULO = "Liturgia de las Horas"

API = f"https://api.github.com/repos/{REPO}"
RAW = f"https://raw.githubusercontent.com/{REPO}/{RAMA}"
CACHE = Path.home() / ".liturgia-de-las-horas"
ESTADO = CACHE / "estado.json"

# Rutas locales (imágenes, CSS, JS) que usa la página: src="icons/x.webp"
_RE_ACTIVOS = re.compile(r'''(?:src|href)\s*=\s*["']([^"'#?]+)["']''', re.I)
_RE_CSS_URL = re.compile(r'''url\(\s*["']?([^"')#?]+)["']?\s*\)''', re.I)


# ---------------------------------------------------------------- descarga
def _get(url: str, aceptar: str | None = None, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "liturgia-app"})
    if aceptar:
        req.add_header("Accept", aceptar)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def version_remota() -> str | None:
    """Identificador del último cambio publicado en GitHub (o None sin red)."""
    try:
        datos = json.loads(_get(f"{API}/commits/{RAMA}"))
        return datos["sha"]
    except Exception:
        pass
    # Si la API no responde (p. ej. límite de consultas), usar el contenido.
    try:
        return hashlib.sha1(_get(f"{RAW}/{PAGINA}")).hexdigest()
    except Exception:
        return None


def descargar_archivo(ruta: str) -> bytes:
    """Baja un archivo del repositorio (API primero, raw como respaldo)."""
    try:
        return _get(f"{API}/contents/{ruta}?ref={RAMA}",
                    aceptar="application/vnd.github.raw")
    except Exception:
        return _get(f"{RAW}/{ruta}")


def activos_locales(html: str) -> set[str]:
    rutas = set(_RE_ACTIVOS.findall(html)) | set(_RE_CSS_URL.findall(html))
    externas = ("http:", "https:", "data:", "mailto:", "tel:", "javascript:", "//")
    return {r.lstrip("./") for r in rutas
            if r and not r.lower().startswith(externas) and ".." not in r}


def sincronizar() -> bool:
    """Descarga la página si cambió. Devuelve True si hay una versión nueva."""
    estado = _leer_estado()
    remota = version_remota()
    if remota is None:                      # sin internet
        return False
    if remota == estado.get("version") and (CACHE / PAGINA).exists():
        return False                        # ya está al día

    html_bytes = descargar_archivo(PAGINA)
    html = html_bytes.decode("utf-8", errors="replace")
    temporal = CACHE / ".nuevo"
    temporal.mkdir(parents=True, exist_ok=True)
    (temporal / PAGINA).write_bytes(html_bytes)
    for ruta in activos_locales(html):
        try:
            destino = temporal / ruta
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(descargar_archivo(ruta))
        except Exception as e:
            print(f"Aviso: no se pudo bajar {ruta}: {e}", file=sys.stderr)

    # Reemplazar la copia anterior solo cuando todo bajó bien
    for f in temporal.rglob("*"):
        if f.is_file():
            final = CACHE / f.relative_to(temporal)
            final.parent.mkdir(parents=True, exist_ok=True)
            f.replace(final)
    _guardar_estado({"version": remota, "actualizado": time.strftime("%Y-%m-%d %H:%M")})
    return True


def _leer_estado() -> dict:
    try:
        return json.loads(ESTADO.read_text("utf-8"))
    except Exception:
        return {}


def _guardar_estado(d: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(d, indent=2), "utf-8")


# ---------------------------------------------------------------- ventana
# Los enlaces a otros sitios (vatican.va, Spotify, Instagram...) se abren en
# el navegador normal; los enlaces internos (#pestañas) siguen en la app.
JS_ENLACES = r"""
document.addEventListener('click', function (e) {
  var a = e.target.closest && e.target.closest('a[href]');
  if (!a) return;
  var url = a.href;
  if (/^(https?:|mailto:|tel:)/i.test(url) && !url.startsWith('file:')) {
    e.preventDefault();
    window.pywebview.api.abrir_externo(url);
  }
}, true);
"""


class Puente:
    def abrir_externo(self, url: str) -> None:
        webbrowser.open(url)


def revisar_periodicamente(ventana) -> None:
    while True:
        time.sleep(MINUTOS_ENTRE_REVISIONES * 60)
        try:
            if sincronizar():
                ventana.evaluate_js("location.reload()")
        except Exception as e:
            print(f"Aviso: no se pudo revisar cambios: {e}", file=sys.stderr)


def main() -> None:
    try:
        import webview  # pywebview
    except ImportError:
        sys.exit("Falta pywebview. Instálalo con:  pip install pywebview")

    CACHE.mkdir(parents=True, exist_ok=True)
    try:
        sincronizar()
    except Exception as e:
        print(f"Aviso: no se pudo actualizar: {e}", file=sys.stderr)

    pagina = CACHE / PAGINA
    if not pagina.exists():
        sys.exit("No hay conexión y todavía no hay una copia guardada. "
                 "Conéctate a internet y abre la app otra vez.")

    ventana = webview.create_window(TITULO, pagina.as_uri(), js_api=Puente(),
                                    width=1200, height=850, min_size=(420, 600))
    ventana.events.loaded += lambda: ventana.evaluate_js(JS_ENLACES)
    webview.start(revisar_periodicamente, ventana)


if __name__ == "__main__":
    main()
