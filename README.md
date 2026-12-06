# LliureX Ninite 🎮🧠

**Tu tienda de apps para LliureX, sin sudo, sin contraseñas, sin tocar el sistema.**

Selecciona apps, pulsa **Instalar** y listo. Todo se descarga en tu carpeta de usuario: `~/Aplicaciones/LliureX-Ninite/`.

> **Versión actual:** v5.2.0 · **Catálogo:** v3.0.1 · **Apps:** 121 · **Sin sudo**

[Icono](https://raw.githubusercontent.com/maxmax567/Linux-Nin/main/lliurex-ninite-icon.png)

---

## 🚀 Descargar

### Opción 1: AppImage (recomendada)

Un solo archivo, doble clic y a correr.

**[⬇️ Descargar LliureX-Ninite-5.2.0.AppImage](https://github.com/maxmax567/Linux-Nin/releases)**

```bash
chmod +x LliureX-Ninite-5.2.0.AppImage
./LliureX-Ninite-5.2.0.AppImage
```

O sin terminal: clic derecho → Propiedades → Permisos → Permitir ejecutar → doble clic.

La primera vez extrae a `~/.cache/lliurex-ninite-appimage`, las siguientes abre al instante.

### Opción 2: Python directo

```bash
python3 lliurex-ninite.py
```

Necesitas `python3` y `python3-tk` (LliureX ya los trae).

### Opción 3: Terminal

```bash
python3 lliurex-ninite.py --list
python3 lliurex-ninite.py --cli --all
python3 lliurex-ninite.py --test-red
```

---

## ✨ Qué hace

| Función | Cómo |
| :--- | :--- |
| **Tienda** | Buscador, categorías, destacados y packs (ej. *Pack Clase*, *Pack Juegos*) |
| **Ficha de app** | Botón 👁️ **Ficha** en cada tarjeta: descripción, web oficial, capturas de Flathub, instalar / desinstalar |
| **Favoritos** | Botón ❤️ / 🤍. Se guarda y tienes categoría **Favoritos** |
| **Exportar / Importar cesta** | Botones 💾 / 📂. Guarda `mi-cesta.json` para poner 20 PCs igual |
| **Desinstalar** | Botón 🗑️ por app o *Desinstalar todo* |
| **Actualizar todo** | Botón *Actualizar todo*: Flatpak + AppImages + Tars |
| **Catálogo online** | Al abrir, comprueba GitHub. Si hay catálogo nuevo, te avisa en amarillo |
| **Proxy / Otra IP** | Botón 🌐 **Proxy / Otra IP** para saltar firewalls por categoría |
| **Probar red** | Botón 🧪 **Probar si el firewall bloquea** |

---

## 🎮🧠 Apps destacadas (121)

### Juegos
- **Roblox (Sober)** - Juega a Roblox en Linux. Sober usa la versión Android oficial, sin Wine. Inicias sesión con tu cuenta normal.
- **Steam**, **Prism Launcher** (Minecraft Java), **Modrinth App** (Minecraft + mods en 1 clic), **Heroic** (Epic / GOG), **Mindustry**, **Blockbench** (modelos 3D para Minecraft)

### IA en local
- **Ollama** - Corre Llama, Qwen, Gemma en local. En terminal: `ollama run llama3.2`
- **LM Studio** - Chat con IA en local con interfaz bonita, servidor OpenAI local
- **Alpaca** - GUI con botones para Ollama, sin terminal
- **Jan** - Alternativa open source a LM Studio

### Clase / Utilidades
- **LibreOffice**, **GIMP**, **Krita**, **Blender**, **VS Code**, **Zed**, **LocalSend** (AirDrop libre), **Telegram**, **Discord**, **Spotify**, **VLC**...

Busca por nombre, categoría o tag: `editar video`, `mates`, `ia`, `minecraft`...

---

## 🛡️ Firewall: ¿y si mi cole bloquea juegos?

**La app NO descarga de páginas de juegos.**

| App | Descarga de |
| :--- | :--- |
| Roblox (Sober) | `dl.flathub.org` |
| Todo Flatpak | `dl.flathub.org` |
| AppImages | `github.com` |
| Catálogo | `raw.githubusercontent.com` |

El firewall bloquea `roblox.com` (categoría *Juegos*), pero `flathub.org` es *Software* y `github.com` es *Desarrollo*. **Es muy posible que aunque la web de Roblox te salga bloqueada, la descarga sí funcione.**

### Prueba primero

```bash
python3 probar-red.py
# o
python3 lliurex-ninite.py --test-red
```

Si te da `6/6 OK`, no necesitas nada.

### Si sí está bloqueado, enruta por otra IP

En la app: **🌐 Proxy / Otra IP** y pega tu proxy:

```
http://192.168.1.100:8080
http://usuario:pass@tu-vps:8080
socks5h://127.0.0.1:1080  (túnel SSH)
```

Otras opciones que funcionan:

1. **Compartir móvil** - Conecta el PC al hotspot. Cambia la IP y el firewall del cole desaparece.
2. **Cloudflare WARP** - Gratis, cifra el tráfico y cambia la IP.
3. **Túnel SSH a tu casa / VPS:**
   ```bash
   ./tunel-ssh.sh usuario@tu-casa
   # en la app: socks5h://127.0.0.1:1080
   ```

⚠️ **No pegues nunca tu contraseña ni tu token de GitHub en un chat.** Solo en tu terminal.

---

## ➕ Añadir apps al catálogo (sin tocar la app)

No edites `Apps.json` a mano. Usa `fusionar.py`.

### 1. Crea `nuevos.json` solo con lo nuevo

```json
{
  "apps": [
    {
      "id": "mi-app",
      "name": "Mi App",
      "desc": "Para qué sirve",
      "category": "Juegos",
      "kind": "flatpak",
      "spec": { "flatpak_id": "com.ejemplo.App" }
    }
  ]
}
```

Tipos que acepta:

- `flatpak` → `spec.flatpak_id`
- `github_appimage` → `spec.repo` + `spec.filename`
- `direct_appimage` → `spec.url` + `spec.filename` (ej. LM Studio)
- `direct_tar` → `spec.url` + `spec.binary_name` + `spec.dest_folder` (ej. Ollama)
- `github_zip` / `github_jar` → `spec.repo`

Ejemplo en `ejemplo_nuevos.json`.

### 2. Fusiona

```bash
python3 fusionar.py Apps.json nuevos.json
# -> crea Apps-fusionado.json, 121 -> 122 apps, v3.0.1 -> v3.0.2

python3 fusionar.py Apps.json nuevos.json --in-place
# -> sobrescribe Apps.json

python3 fusionar.py Apps.json nuevos.json --dry-run
# -> solo dice qué cambiaría
```

Si el `id` ya existe, lo **actualiza**. Si no, lo **añade**. Si falta `uninstall` / `check`, los genera solo.

### 3. Sube a GitHub

```bash
./subir-a-github.sh "Añado Mi App"
```

O en la web de GitHub: `Add file` → `Upload files` → arrastra `Apps.json`.

En la app, pulsa **Actualizar catálogo** y ya sale la nueva app.

---

## 📁 Archivos de este repo

```
LliureX-Ninite-5.2.0.AppImage   -> La app, 1 archivo, doble clic
lliurex-ninite.py               -> La app en Python (v5.2.0)
Apps.json                       -> Catálogo (v3.0.1, 121 apps)
fusionar.py                     -> Fusiona Apps.json + nuevos.json
nuevos.json                     -> Últimas 9 apps añadidas (Roblox, Ollama, LM Studio...)
ejemplo_nuevos.json             -> Ejemplo para copiar
probar-red.py                   -> Prueba si el firewall bloquea Flathub/GitHub
tunel-ssh.sh                    -> Túnel SSH para otra IP
crear-appimage-real.sh          -> Crea AppImage Type 2 real con appimagetool
subir-a-github.sh               -> Sube todo a GitHub en 1 comando
LliureX-Ninite.desktop          -> Acceso directo
instalar.sh                     -> Instalador opcional
```

---

## ❓ Preguntas frecuentes

**¿Necesito sudo / contraseña de administrador?**
No. Todo va en `~/Aplicaciones/LliureX-Ninite/` y `~/.local/bin`. Flatpak usa `--user`.

**¿Roblox es oficial?**
No. En Linux no hay Roblox oficial. Sober es la forma recomendada: usa la versión Android oficial, sin Wine. Algunos juegos con anti-cheat muy estricto pueden no ir.

**¿Ollama cómo se usa?**
Después de instalar, abre terminal y escribe `ollama run llama3.2`. Si no quieres terminal, instala **Alpaca**.

**¿LM Studio no se instala?**
LM Studio es AppImage directo de `lmstudio.ai`. Si la URL de última versión cambia, descárgalo de la web y dime.

**¿Puedo usar la app sin internet?**
Sí. Lleva catálogo integrado. Si no hay internet, usa el catálogo offline y te avisa.

**¿Dónde se guardan mis favoritos / proxy?**
- Favoritos: `~/.cache/lliurex-ninite/favoritos.json`
- Proxy: `~/.config/lliurex-ninite/proxy.txt`

**¿Cómo desinstalo una app?**
Botón 🗑️ en su tarjeta, o `python3 lliurex-ninite.py --uninstall roblox`.

---

## 🔒 Seguridad

- Sin sudo, sin `apt`, sin tocar `/usr` ni el sistema.
- Las descargas vienen de Flathub, GitHub y webs oficiales (Ollama, LM Studio).
- El proxy solo se guarda en tu PC, nunca se sube a GitHub.
- No subas tu token de GitHub a ningún chat.

---

## 👤 Autor

Hecho para LliureX, para clase y para jugar sin complicaciones.

Repo: https://github.com/maxmax567/Linux-Nin

¿Ideas? Abre un Issue con la app que quieres y te preparo el `nuevos.json`.
