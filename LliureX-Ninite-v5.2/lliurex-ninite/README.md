# LliureX Ninite v5.0 - Tienda + catalogo GitHub + ficha + favoritos + exportar cesta

## Novedades v5.0 (lo indicado)
- **Ficha de app**: boton 👁️ Ficha por tarjeta. Descripcion, Flatpak ID / repo, tags, web oficial, instalar/desinstalar desde la ficha. Para Flatpak, carga info de Flathub (icono, resumen, capturas) con cache de 7 dias.
- **Favoritos**: ❤️/🤍 por app. Se guarda en ~/.cache/lliurex-ninite/favoritos.json. Categoria nueva `Favoritos` en la barra lateral.
- **Exportar / Importar cesta**: botones 💾 Exportar cesta / 📂 Importar cesta. Guarda `mi-cesta.json` con {tipo, catalog_version, apps:[ids]}. Ideal para preparar 20 PCs igual.
- **Aviso automatico de catalogo nuevo**: al abrir, comprueba GitHub en segundo plano. Si hay v nueva, la cabecera se pone en amarillo: `Hay catalogo nuevo vX - pulsa Actualizar catalogo`.
- **Buscar por tags**: ahora busca tambien en tags (ej. `editar video`, `mates`).
- **fusionar.py**: script para fusionar Apps.json + nuevos.json (ver abajo).

## fusionar.py - anadir apps sin tocar la app
```bash
python3 fusionar.py Apps.json nuevos.json
# -> crea Apps-fusionado.json, sube catalog_version 3.0.0 -> 3.0.1
python3 fusionar.py Apps.json nuevos.json --in-place
# -> sobrescribe Apps.json
python3 fusionar.py Apps.json nuevos.json --dry-run
# -> solo muestra que cambiaria
```
- `nuevos.json` puede ser: `{apps:[...]}` o `[{...}]` o una sola app `{id:...}`
- Si el id ya existe, lo ACTUALIZA. Si no, lo AÑADE.
- Valida: id, name, kind, spec. Si falta uninstall/check, los genera solo.
- Ordena por categoria + nombre, actualiza total y fecha.
- Ejemplo en `ejemplo_nuevos.json`.

## Tu repo
- https://github.com/maxmax567/Linux-Nin - archivo `Apps.json` (mayuscula, la app lo prueba primero)
- Para anadir apps: crea `nuevos.json` -> `python3 fusionar.py Apps.json nuevos.json` -> sube el fusionado como `Apps.json` -> en la app `Actualizar catalogo`.


---
# LliureX Ninite v4.0 - Pseudo tienda + catalogo en GitHub, sin sudo

## Novedades v4.0
- **Catalogo en GitHub**: la app lee `https://raw.githubusercontent.com/maxmax567/Linux-Nin/main/Apps.json` al abrir. Si hay version nueva, usa ese catalogo. Si no hay internet, usa el integrado + cache.
- **Actualizar catalogo** en la tienda + muestra `Catalogo vX.X.X • online / offline` en la cabecera.
- **Desinstalar**: boton 🗑️ por app si esta instalada + `Desinstalar cesta` para las marcadas. Solo con JSON (flatpak uninstall, borrar AppImage/carpeta + .desktop + enlace).
- **Actualizar todo**: `flatpak update --user` + re-descargar ultima version de las AppImage/Tar/JAR que ya tienes.
- **Comprobar actualizaciones**: compara version del catalogo en GitHub + `flatpak update --dry-run` + cuenta instaladas.
- **CLI nuevo**: `python3 lliurex-ninite.py --uninstall <id>`, `--update-all`, `--check-updates`
- **Soporte github_jar**: Mindustry y futuros JAR desde GitHub ya van por JSON, sin codigo extra.
- 112 apps, 9 categorias, mismo formato de tienda.

## Tu repo
- Repo: https://github.com/maxmax567/Linux-Nin
- Archivo: `Apps.json` (con mayuscula, la app lo prueba primero, luego `apps.json` en minusculas)
- Para añadir una app: edita `Apps.json` en GitHub, sube `catalog_version` (ej. 3.0.0 -> 3.0.1) y la app lo vera al abrir o con `Actualizar catalogo`.


---
# LliureX Ninite v3.0 - Pseudo tienda, 112 apps sin sudo

## Novedades v3.0

- 112 apps en 9 categorias: Juegos, Comunicacion, Creatividad, Desarrollo, Multimedia, Oficina y Estudio, Educacion, Internet, Utilidades
- Formato tienda: barra lateral de categorias con contadores, destacados de la semana, buscador, orden y filtro Solo instaladas
- Cesta: contador, packs rapidos (Juegos, Creatividad, Programar, Creador, Clase, Top 10)
- Mismo formato de tarjetas, mismo boton INSTALAR, sin sudo
- Metodos: AppImage / Tar oficial / Flatpak --user

# LliureX Ninite v2.0 - 26 apps sin sudo

## Novedades v2.0

- 26 apps en total: 10 juegos + 16 apps populares
- Buscador + filtro por categoria + packs rapidos (Juegos, Creatividad, Clase/Oficina)
- 3 formas de instalar sin sudo: AppImage / Tar oficial / Flatpak --user
- Nuevos: Prism Launcher (Minecraft), Heroic (Epic/GOG), osu!lazer, Luanti, RetroArch, SuperTuxKart, Lutris, Telegram, Signal, Zoom, GIMP, Krita, Blender, Inkscape, Kdenlive, VS Code, Godot, VLC, OBS, Audacity, Spotify, LibreOffice, Thunderbird

# LliureX Ninite - Instalador sin sudo

Como Ninite, pero para LliureX y SIN sudo, SIN contrasena.

Marcas lo que quieres y lo descarga e instala en tu carpeta de usuario.

## Apps que instala

| App | Como lo instala (sin sudo) | Donde queda |
|---|---|---|
| ArtCraft Launcher | AppImage oficial de GitHub storytold/craft-launcher (ultima version) | ~/Aplicaciones/LliureX-Ninite/ArtCraft-Launcher.AppImage |
| Steam | steam_latest.tar.gz oficial de Valve | ~/Aplicaciones/LliureX-Ninite/Steam/ |
| Discord | tar.gz oficial de discord.com/api/download | ~/Aplicaciones/LliureX-Ninite/Discord/ |
| Mindustry | Mindustry.jar oficial de GitHub Anuken/Mindustry | ~/Aplicaciones/LliureX-Ninite/Mindustry/ |

Si no tienes Java, Mindustry descarga automaticamente un Java portable Temurin 17 en tu carpeta, tambien sin sudo.

Todo crea su acceso directo en el menu (~/.local/share/applications/) y un lanzador en ~/.local/bin/.

## Como usarlo

### Opcion 1 - Doble clic (la facil)

1. Descomprime el ZIP.
2. Doble clic en instalar.sh -> Ejecutar.
3. Marca las apps -> INSTALAR SELECCIONADAS.
4. Busca las apps en el menu. Si no aparecen al instante, cierra sesion y vuelve a entrar.

### Opcion 2 - Terminal

```bash
chmod +x lliurex-ninite.py
python3 lliurex-ninite.py
python3 lliurex-ninite.py --cli --all
```

## Por que sin sudo?

En LliureX (colegios / institutos) normalmente no tienes permisos de administrador y la LliureX Store pide contrasena de admin.

Esta app NUNCA usa sudo ni apt. Solo descarga los paquetes oficiales y los descomprime en tu casa (~/). Por eso no toca el sistema.

## Problemas frecuentes

Steam pide librerias de 32 bits: es normal la primera vez. Si te pide instalar paquetes del sistema, eso si necesita admin.

Mindustry no abre: abre un terminal y ejecuta ~/Aplicaciones/LliureX-Ninite/Mindustry/Mindustry.sh para ver el error.

Discord / ArtCraft no aparecen en el menu: cierra sesion y vuelve a entrar, o ejecuta update-desktop-database ~/.local/share/applications/

## Seguridad

Solo descarga de fuentes oficiales: GitHub (ArtCraft / Mindustry), Valve (Steam) y Discord. No ejecuta nada con sudo. Codigo abierto en un solo archivo Python.
