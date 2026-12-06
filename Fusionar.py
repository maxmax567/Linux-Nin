#!/usr/bin/env python3
"""
Fusionar Apps.json + nuevos.json -> Apps-fusionado.json
Para LliureX Ninite / Linux-Nin

Uso:
  python3 fusionar.py Apps.json nuevos.json
  python3 fusionar.py Apps.json nuevos.json -o Apps.json --in-place
  python3 fusionar.py Apps.json nuevos.json --version 3.0.1
  python3 fusionar.py Apps.json nuevos.json --dry-run

Formatos de nuevos.json que acepta (los 3):
  1) Catalogo completo: {"catalog_version": "3.0.1", "apps": [ {...}, {...} ]}
  2) Lista: [ {...}, {...} ]
  3) Una sola app: {"id": "nueva", "name": "...", "kind": "flatpak", "spec": {...}}

Si una app ya existe (mismo id), la ACTUALIZA (sustituye).
Si no existe, la AÑADE.
Si le falta uninstall/check, los genera solo segun su kind.
Sube catalog_version en parche (3.0.0 -> 3.0.1) salvo que le pases --version o nuevos.json traiga catalog_version.
No pide sudo. No toca la app, solo el JSON.
"""

import argparse, json, sys, datetime
from pathlib import Path

KINDS_VALIDOS = {"flatpak", "github_appimage", "direct_tar", "github_zip", "github_jar", "direct_appimage"}

def bump_patch(v):
    try:
        parts = str(v).strip().split(".")
        while len(parts) < 3: parts.append("0")
        parts[2] = str(int(parts[2]) + 1)
        return ".".join(parts[:3])
    except Exception:
        return "3.0.1"

def generar_uninstall_check(app):
    kind = app.get("kind")
    spec = app.get("spec", {})
    if kind == "flatpak":
        fid = spec.get("flatpak_id", "")
        app["uninstall"] = {"kind": "flatpak", "flatpak_id": fid}
        app["check"] = {"kind": "flatpak", "flatpak_id": fid}
    elif kind == "github_appimage":
        app["uninstall"] = {"kind": "file", "path": f"~/Aplicaciones/LliureX-Ninite/{spec.get('filename','')}", "desktop_id": spec.get("desktop_id", app["id"]), "link": spec.get("link")}
        app["check"] = {"kind": "file", "filename": spec.get("filename","")}
    elif kind == "direct_appimage":
        app["uninstall"] = {"kind": "file", "path": f"~/Aplicaciones/LliureX-Ninite/{spec.get('filename','')}", "desktop_id": spec.get("desktop_id", app["id"]), "link": spec.get("link")}
        app["check"] = {"kind": "file", "filename": spec.get("filename","")}
    elif kind in ("direct_tar", "github_zip", "github_jar"):
        folder = spec.get("dest_folder", app["id"])
        app["uninstall"] = {"kind": "folder", "folder": folder, "desktop_id": spec.get("desktop_id", app["id"]), "link": spec.get("link")}
        if kind == "direct_tar":
            app["check"] = {"kind": "folder_binary", "folder": folder, "binary": spec.get("binary_name","")}
        elif kind == "github_zip":
            app["check"] = {"kind": "folder_prefix", "folder": folder, "prefix": "Godot"}
        else:  # github_jar
            app["check"] = {"kind": "file_in_folder", "folder": folder, "filename": spec.get("jar_name","")}
    return app

def validar_app(app, idx=""):
    errores = []
    if not isinstance(app, dict):
        return [f"App {idx}: no es un objeto JSON"]
    for campo in ["id", "name", "kind", "spec"]:
        if not app.get(campo):
            errores.append(f"App {app.get('id','?')} ({idx}): falta '{campo}'")
    if app.get("kind") not in KINDS_VALIDOS:
        errores.append(f"App {app.get('id','?')}: kind '{app.get('kind')}' no valido. Usa: {', '.join(sorted(KINDS_VALIDOS))}")
    if not isinstance(app.get("spec"), dict):
        errores.append(f"App {app.get('id','?')}: 'spec' debe ser un objeto")
    else:
        spec = app["spec"]
        if app.get("kind") == "flatpak" and not spec.get("flatpak_id"):
            errores.append(f"App {app.get('id')}: flatpak necesita spec.flatpak_id")
        if app.get("kind") == "github_appimage" and (not spec.get("repo") or not spec.get("filename")):
            errores.append(f"App {app.get('id')}: github_appimage necesita spec.repo y spec.filename")
        if app.get("kind") == "direct_tar" and (not spec.get("url") or not spec.get("binary_name") or not spec.get("dest_folder")):
            errores.append(f"App {app.get('id')}: direct_tar necesita spec.url, spec.binary_name y spec.dest_folder")
        if app.get("kind") in ("github_zip", "github_jar") and not spec.get("repo"):
            errores.append(f"App {app.get('id')}: {app.get('kind')} necesita spec.repo")
        if app.get("kind") == "direct_appimage" and (not spec.get("url") or not spec.get("filename")):
            errores.append(f"App {app.get('id')}: direct_appimage necesita spec.url y spec.filename")
    return errores

def cargar_nuevos(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "apps" in data:
        return data.get("apps", []), data
    if isinstance(data, list):
        return data, {}
    if isinstance(data, dict) and "id" in data:
        return [data], {}
    raise ValueError("nuevos.json no reconocido. Usa: {apps:[...]} o [...] o una sola app {id:...}")

def main():
    p = argparse.ArgumentParser(description="Fusiona Apps.json + nuevos.json para LliureX Ninite")
    p.add_argument("base", help="Apps.json actual (ej. Apps.json)")
    p.add_argument("nuevos", help="nuevos.json con las apps a añadir/actualizar")
    p.add_argument("-o", "--output", default="Apps-fusionado.json", help="Archivo de salida (por defecto Apps-fusionado.json)")
    p.add_argument("--in-place", action="store_true", help="Sobrescribir el Apps.json original en vez de crear Apps-fusionado.json")
    p.add_argument("--version", default=None, help="Forzar catalog_version (ej. 3.0.1). Si no, sube parche o usa la de nuevos.json")
    p.add_argument("--no-bump", action="store_true", help="No subir catalog_version")
    p.add_argument("--dry-run", action="store_true", help="Solo mostrar que cambiaria, sin escribir")
    args = p.parse_args()

    base_path = Path(args.base)
    nuevos_path = Path(args.nuevos)
    if not base_path.exists():
        print(f"❌ No existe {base_path}", file=sys.stderr); return 1
    if not nuevos_path.exists():
        print(f"❌ No existe {nuevos_path}", file=sys.stderr); return 1

    try:
        base = json.loads(base_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"❌ {base_path} no es JSON valido: {e}", file=sys.stderr); return 1
    if "apps" not in base or not isinstance(base["apps"], list):
        print(f"❌ {base_path} no tiene 'apps' como lista", file=sys.stderr); return 1

    try:
        nuevos_apps, nuevos_meta = cargar_nuevos(nuevos_path)
    except Exception as e:
        print(f"❌ {nuevos_path}: {e}", file=sys.stderr); return 1

    # Validar nuevas
    errores = []
    for i, a in enumerate(nuevos_apps):
        errores += validar_app(a, f"#{i}")
    if errores:
        print("❌ Errores en nuevos.json:", file=sys.stderr)
        for e in errores: print(f"  - {e}", file=sys.stderr)
        print("\nEjemplo minimo flatpak:", file=sys.stderr)
        print('  {"id":"ejemplo","name":"Ejemplo","desc":"Para que sirve","category":"Juegos","kind":"flatpak","spec":{"flatpak_id":"com.ejemplo.App"}}', file=sys.stderr)
        return 1

    # Fusionar
    por_id = {a["id"]: a for a in base["apps"]}
    anadidas, actualizadas = [], []
    for a in nuevos_apps:
        # Rellenar campos por defecto si faltan
        a.setdefault("category", "Utilidades")
        a.setdefault("size", "")
        a.setdefault("method", "")
        a.setdefault("icon_emoji", "")
        a.setdefault("featured", False)
        a.setdefault("tags", [a.get("category","").lower(), a.get("name","").lower()])
        # Generar uninstall/check si faltan
        if "uninstall" not in a or "check" not in a:
            a = generar_uninstall_check(a)
        if a["id"] in por_id:
            por_id[a["id"]] = a
            actualizadas.append(a["id"])
        else:
            por_id[a["id"]] = a
            anadidas.append(a["id"])

    fusion = list(por_id.values())
    # Ordenar como siempre: categoria + nombre
    fusion.sort(key=lambda x: (x.get("category",""), x.get("name","").lower()))

    # Version
    vieja = str(base.get("catalog_version", "3.0.0"))
    if args.version:
        nueva_version = args.version
    elif nuevos_meta.get("catalog_version") and str(nuevos_meta["catalog_version"]) != vieja:
        nueva_version = str(nuevos_meta["catalog_version"])
    elif args.no_bump:
        nueva_version = vieja
    else:
        nueva_version = bump_patch(vieja)

    # Featured y packs: fusionar
    featured = list(base.get("featured", []))
    for f in nuevos_meta.get("featured", []):
        if f not in featured: featured.append(f)
    packs = dict(base.get("packs", {}))
    packs.update(nuevos_meta.get("packs", {}))

    salida = {
        "schema_version": base.get("schema_version", 1),
        "catalog_version": nueva_version,
        "updated": datetime.date.today().isoformat(),
        "app_name": base.get("app_name", "LliureX Ninite"),
        "description": base.get("description", ""),
        "categories": base.get("categories", []),
        "featured": featured,
        "packs": packs,
        "total": len(fusion),
        "apps": fusion,
    }

    print(f"📦 Base: {base_path} v{vieja} ({len(base['apps'])} apps)")
    print(f"➕ Nuevas: {len(anadidas)} -> {', '.join(anadidas) if anadidas else 'ninguna'}")
    print(f"🔄 Actualizadas: {len(actualizadas)} -> {', '.join(actualizadas) if actualizadas else 'ninguna'}")
    print(f"✅ Total: {len(fusion)} apps, version {vieja} -> {nueva_version}")
    print(f"📅 Updated: {salida['updated']}")
    if args.dry_run:
        print("👀 Dry-run: no se escribio nada")
        return 0

    out_path = base_path if args.in_place else Path(args.output)
    # Si --in-place y -o no se dio, out es base. Si se dio -o y --in-place, prioriza in-place con aviso
    if args.in_place:
        out_path = base_path
    out_path.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"💾 Guardado en {out_path} ({out_path.stat().st_size} caracteres)")
    print(f"➡️ Ahora sube {out_path.name} a tu repo GitHub como Apps.json y la app lo vera con 'Actualizar catalogo'")
    return 0

if __name__ == "__main__":
    sys.exit(main())
