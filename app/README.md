# App de escritorio — Liturgia de las Horas

Una ventana de escritorio (Windows, Mac o Linux) que muestra la página web de este repositorio.

**Está conectada a la página:** al abrirse descarga la versión más reciente de `index.html` (y sus imágenes) desde GitHub, y después revisa cada 5 minutos si hay cambios. Cuando haces un cambio en la página y lo subes a GitHub, la app lo muestra sola. Sin internet, abre la última copia guardada.

## Cómo usarla

1. Instala Python 3.9 o más reciente (python.org).
2. En esta carpeta, instala lo necesario:
   ```
   pip install -r requirements.txt
   ```
3. Abre la app:
   ```
   python liturgia_app.py
   ```

Los enlaces a otros sitios (Spotify, Instagram, vatican.va…) se abren en tu navegador.

## Crear un programa que se abra con doble clic (opcional)

```
pip install pyinstaller
pyinstaller --onefile --windowed --name "Liturgia de las Horas" liturgia_app.py
```
El programa queda en la carpeta `dist/`.

## Ajustes

Al principio de `liturgia_app.py` puedes cambiar el repositorio, la rama o cada cuántos minutos revisa cambios (`MINUTOS_ENTRE_REVISIONES`). La copia guardada está en la carpeta `.liturgia-de-las-horas` de tu usuario.
