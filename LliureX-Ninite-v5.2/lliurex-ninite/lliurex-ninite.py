#!/usr/bin/env python3
# LliureX Ninite v5.0 - Pseudo tienda + catalogo GitHub + ficha + favoritos + exportar cesta, sin sudo
import os, sys, json, shutil, stat, tarfile, threading, urllib.request, subprocess, zipfile
from pathlib import Path
VERSION="5.2.0"
# Catalogo remoto - tu repo. La app prueba Apps.json (como lo subiste) y luego apps.json (minusculas)
CATALOG_URLS=[
    "https://raw.githubusercontent.com/maxmax567/Linux-Nin/main/Apps.json",
    "https://raw.githubusercontent.com/maxmax567/Linux-Nin/main/apps.json",
]
CATALOG_VERSION_EMBEDDED="3.0.0"
APP_NAME="LliureX Ninite"
HOME=Path.home()
BASE=HOME/"Aplicaciones"/"LliureX-Ninite"
BIN_DIR=HOME/".local"/"bin"
DESKTOP_DIR=HOME/".local"/"share"/"applications"
TMP_DIR=Path("/tmp")/"lliurex-ninite"
for d in [BASE,BIN_DIR,DESKTOP_DIR,TMP_DIR]:
    d.mkdir(parents=True, exist_ok=True)
HEADERS={"User-Agent":"LliureX-Ninite/5.2 (Linux; sin sudo)"}
# --- v5.2: Proxy / otra IP para saltar firewall por categoria ---
# Orden: --proxy CLI > env LLIUREX_PROXY > env HTTP_PROXY/HTTPS_PROXY > ~/.config/lliurex-ninite/proxy.txt / proxy.json
PROXY_CONFIG_FILE=Path.home()/".config"/"lliurex-ninite"/"proxy.txt"
PROXY_CONFIG_JSON=Path.home()/".config"/"lliurex-ninite"/"proxy.json"
CLI_PROXY=None
def get_proxy():
    if CLI_PROXY: return CLI_PROXY
    import os as _os
    for k in ["LLIUREX_PROXY","HTTP_PROXY","HTTPS_PROXY","http_proxy","https_proxy"]:
        v=_os.environ.get(k)
        if v and v.strip(): return v.strip()
    try:
        if PROXY_CONFIG_JSON.exists():
            d=json.loads(PROXY_CONFIG_JSON.read_text(encoding="utf-8"))
            if d.get("proxy"): return str(d["proxy"]).strip()
    except Exception: pass
    try:
        if PROXY_CONFIG_FILE.exists():
            v=PROXY_CONFIG_FILE.read_text(encoding="utf-8").strip()
            if v and not v.startswith("#"): return v
    except Exception: pass
    return ""
def save_proxy(proxy):
    try:
        PROXY_CONFIG_FILE.parent.mkdir(parents=True,exist_ok=True)
        if not proxy:
            if PROXY_CONFIG_FILE.exists(): PROXY_CONFIG_FILE.unlink()
            if PROXY_CONFIG_JSON.exists(): PROXY_CONFIG_JSON.unlink()
            return True
        PROXY_CONFIG_FILE.write_text(proxy.strip()+"\n",encoding="utf-8")
        PROXY_CONFIG_JSON.write_text(json.dumps({"proxy":proxy.strip()},ensure_ascii=False,indent=2),encoding="utf-8")
        return True
    except Exception as e:
        log(f"  No se pudo guardar proxy: {e}"); return False
def proxy_env_for_subprocess():
    import os as _os
    env=dict(_os.environ)
    pr=get_proxy()
    if pr:
        env["HTTP_PROXY"]=pr; env["HTTPS_PROXY"]=pr; env["http_proxy"]=pr; env["https_proxy"]=pr; env["ALL_PROXY"]=pr; env["all_proxy"]=pr
    return env
def build_proxy_opener():
    pr=get_proxy()
    if not pr or pr.startswith("socks"): return urllib.request.build_opener()
    return urllib.request.build_opener(urllib.request.ProxyHandler({"http":pr,"https":pr}))
def test_red():
    urls=[("Flathub (descargas juegos)","https://dl.flathub.org/repo/flathub.flatpakrepo"),("Flathub API","https://flathub.org/api/v2/appstream/org.vinegarhq.Sober"),("GitHub raw (catalogo)","https://raw.githubusercontent.com/maxmax567/Linux-Nin/main/Apps.json"),("GitHub","https://github.com"),("Ollama (tar)","https://ollama.com/download/ollama-linux-amd64.tgz"),("LM Studio","https://lmstudio.ai/download/latest/linux/x64")]
    pr=get_proxy()
    print(f"Proxy actual: {pr or '(sin proxy, IP directa)'}")
    ok=0
    for nombre,url in urls:
        done=False
        for method in ["HEAD","GET"]:
            try:
                req=urllib.request.Request(url,headers=HEADERS,method=method)
                with build_proxy_opener().open(req,timeout=15) as r:
                    if method=="GET": r.read(1024)
                    print(f"  ✅ {nombre}: OK HTTP {r.status}"); ok+=1; done=True; break
            except Exception as e:
                if method=="HEAD": continue
                print(f"  ❌ {nombre}: BLOQUEADO / FALLO - {str(e)[:180]}")
        if not done and False: pass
    print(f"\nResultado: {ok}/{len(urls)} accesibles")
    if ok==len(urls): print("→ Tu red NO bloquea las descargas de la app. Aunque bloquee webs de juegos, Flathub/GitHub pasan.")
    elif ok>0: print("→ Algunas van y otras no. Con proxy/VPN (otra IP) las bloqueadas suelen pasar.")
    else: print("→ Todo bloqueado. Necesitas otra IP: proxy, VPN/WARP o compartir movil.")
    return ok

def log(m): print(m, flush=True)
def download_with_progress(url,dest,on_progress=None):
    _pr=get_proxy()
    if _pr.startswith("socks"):
        import subprocess as _sp
        dest.parent.mkdir(parents=True,exist_ok=True)
        cmd=["curl","-L","--fail","--proxy",_pr,"-o",str(dest),"-A",HEADERS["User-Agent"],url]
        log(f"  Descargando con curl + proxy SOCKS {_pr} ...")
        rr=_sp.run(cmd,capture_output=True,text=True,timeout=600)
        if rr.returncode!=0: raise RuntimeError(f"curl proxy fallo: {(rr.stderr or chr(10))[-500:]}")
        if on_progress: on_progress(100)
        return dest
    req=urllib.request.Request(url,headers=HEADERS)
    with build_proxy_opener().open(req,timeout=120) as r:
        total=int(r.headers.get("Content-Length") or 0); downloaded=0
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest,"wb") as f:
            while True:
                chunk=r.read(1024*256)
                if not chunk: break
                f.write(chunk); downloaded+=len(chunk)
                if on_progress and total: on_progress(downloaded,total)
    return dest
def github_latest_assets(repo):
    url=f"https://api.github.com/repos/{repo}/releases/latest"
    req=urllib.request.Request(url,headers={**HEADERS,"Accept":"application/vnd.github+json"})
    with build_proxy_opener().open(req,timeout=30) as r: data=json.loads(r.read().decode())
    return data.get("assets",[]),data.get("tag_name","")
def pick_asset(assets,must_contain=(),must_end=(),not_contain=(),exact_name=None):
    for a in assets:
        name=a.get("name",""); low=name.lower()
        if exact_name and name!=exact_name: continue
        if any(x.lower() not in low for x in must_contain): continue
        if must_end and not any(low.endswith(e.lower()) for e in must_end): continue
        if any(x.lower() in low for x in not_contain): continue
        return a
    return None
def make_executable(p):
    try:
        st=p.stat(); os.chmod(p,st.st_mode|stat.S_IEXEC|stat.S_IXGRP|stat.S_IXOTH)
    except Exception: pass
def create_desktop(app_id,name,exec_cmd,comment,icon="",categories="Game;"):
    content="[Desktop Entry]\nType=Application\nVersion=1.0\n"
    content+=f"Name={name}\nComment={comment}\nExec={exec_cmd}\nIcon={icon}\nTerminal=false\nCategories={categories}\nStartupNotify=true\n"
    f=DESKTOP_DIR/f"{app_id}.desktop"; f.write_text(content,encoding="utf-8"); make_executable(f)
    try:
        if shutil.which("update-desktop-database"): os.system(f"update-desktop-database {DESKTOP_DIR} >/dev/null 2>&1")
    except Exception: pass
    return f
def make_symlink(target,link_name):
    link=BIN_DIR/link_name
    try:
        if link.is_symlink() or link.exists(): link.unlink()
        link.symlink_to(target)
    except Exception as e: log(f"  Aviso enlace: {e}")
    return link
def extract_archive(archive,dest):
    dest.mkdir(parents=True,exist_ok=True)
    if archive.suffix==".zip":
        with zipfile.ZipFile(archive) as zf: zf.extractall(dest)
        return
    with tarfile.open(archive,"r:*") as tf:
        members=[m for m in tf.getmembers() if not (m.name.startswith("/") or ".." in m.name)]
        tf.extractall(dest,members=members)
def run_cmd(cmd,logfn=log):
    logfn(f"  $ {' '.join(cmd)}")
    _pr=get_proxy()
    if _pr: logfn(f"  (con proxy/otra IP: {_pr})")
    r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=900,env=proxy_env_for_subprocess())
    if r.returncode!=0: raise RuntimeError(f"Comando fallo: {(r.stdout or '')[-2000:]}")
    return r
def check_artcraft(): return (BASE/"ArtCraft-Launcher.AppImage").exists()
def check_steam(): return (BASE/"Steam"/"steam.sh").exists()
def check_discord(): return (BASE/"Discord"/"Discord").exists()
def check_mindustry(): return (BASE/"Mindustry"/"Mindustry.jar").exists()
def check_appimage_file(fn): return (BASE/fn).exists()
def check_flatpak_app(fid):
    if not shutil.which("flatpak"): return False
    r=subprocess.run(["flatpak","info","--user",fid],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if r.returncode==0: return True
    r2=subprocess.run(["flatpak","info",fid],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return r2.returncode==0
def check_tar_binary(folder_name,binary_name):
    folder=BASE/folder_name
    if not folder.exists(): return False
    return (folder/binary_name).exists() or any(folder.rglob(binary_name))
def check_godot():
    folder=BASE/"Godot"
    if not folder.exists(): return False
    return any(p.name.startswith("Godot") and p.is_file() for p in folder.iterdir())
def install_artcraft(on_progress=None,logfn=log):
    logfn("ArtCraft: buscando ultima version...")
    dest=BASE/"ArtCraft-Launcher.AppImage"
    assets,tag=github_latest_assets("storytold/craft-launcher")
    asset=pick_asset(assets,must_contain=["linux"],must_end=[".AppImage"],not_contain=["aarch64","arm"])
    if not asset: asset=pick_asset(assets,must_end=[".AppImage"],not_contain=["aarch64"])
    if not asset: raise RuntimeError("No se encontro AppImage")
    logfn(f"  Version {tag} - {asset['name']}")
    download_with_progress(asset["browser_download_url"],dest,on_progress); make_executable(dest)
    create_desktop("artcraft-launcher","ArtCraft Launcher",f'"{dest}"',"Suite creativa ArtCraft",categories="Graphics;Office;")
    make_symlink(dest,"artcraft-launcher"); logfn("ArtCraft instalado."); return True
def install_steam(on_progress=None,logfn=log):
    logfn("Steam: descargando tar.gz oficial de Valve...")
    tmp=TMP_DIR/"steam_latest.tar.gz"; download_with_progress("https://repo.steampowered.com/steam/archive/precise/steam_latest.tar.gz",tmp,on_progress)
    ex=TMP_DIR/"steam_extract"
    if ex.exists(): shutil.rmtree(ex)
    ex.mkdir(parents=True,exist_ok=True); extract_archive(tmp,ex)
    found=list(ex.rglob("steam.sh"))
    if not found: raise RuntimeError("No se encontro steam.sh")
    dest_folder=BASE/"Steam"
    if dest_folder.exists(): shutil.rmtree(dest_folder)
    shutil.copytree(found[0].parent,dest_folder); s=dest_folder/"steam.sh"; make_executable(s)
    create_desktop("steam-lliurex","Steam",f'"{s}"',"Steam - tu biblioteca",categories="Game;"); make_symlink(s,"steam"); logfn("Steam instalado."); return True
def install_discord(on_progress=None,logfn=log):
    logfn("Discord: descargando tar.gz oficial...")
    tmp=TMP_DIR/"discord.tar.gz"; download_with_progress("https://discord.com/api/download?platform=linux&format=tar.gz",tmp,on_progress)
    ex=TMP_DIR/"discord_extract"
    if ex.exists(): shutil.rmtree(ex)
    ex.mkdir(parents=True,exist_ok=True); extract_archive(tmp,ex)
    binary=None
    for c in ex.rglob("Discord"):
        if c.is_file() and c.name=="Discord": binary=c; break
    if not binary: raise RuntimeError("No se encontro Discord")
    dest_folder=BASE/"Discord"
    if dest_folder.exists(): shutil.rmtree(dest_folder)
    shutil.copytree(binary.parent,dest_folder); b=dest_folder/"Discord"; make_executable(b)
    create_desktop("discord-lliurex","Discord",f'"{b}"',"Discord - chat",categories="Network;Chat;"); make_symlink(b,"discord"); logfn("Discord instalado."); return True
def ensure_java(logfn=log):
    j=shutil.which("java")
    if j: logfn(f"  Java: {j}"); return "java"
    logfn("  Java no encontrado. Descargando Temurin 17 portable...")
    jd=BASE/"java-temurin"; jb=jd/"bin"/"java"
    if jb.exists(): return str(jb)
    tmp=TMP_DIR/"temurin.tar.gz"; download_with_progress("https://api.adoptium.net/v3/binary/latest/17/ga/linux/x64/jre/hotspot/normal/eclipse",tmp)
    ex=TMP_DIR/"temurin_extract"
    if ex.exists(): shutil.rmtree(ex)
    ex.mkdir(parents=True,exist_ok=True); extract_archive(tmp,ex); sub=next(ex.iterdir())
    if jd.exists(): shutil.rmtree(jd)
    shutil.copytree(sub,jd); make_executable(jd/"bin"/"java"); return str(jb)
def install_mindustry(on_progress=None,logfn=log):
    logfn("Mindustry: descargando Mindustry.jar...")
    dd=BASE/"Mindustry"; dd.mkdir(parents=True,exist_ok=True); jar=dd/"Mindustry.jar"
    try:
        assets,tag=github_latest_assets("Anuken/Mindustry"); a=pick_asset(assets,must_end=["Mindustry.jar"]); url=a["browser_download_url"] if a else "https://github.com/Anuken/Mindustry/releases/latest/download/Mindustry.jar"
    except Exception: url="https://github.com/Anuken/Mindustry/releases/latest/download/Mindustry.jar"
    download_with_progress(url,jar,on_progress); jc=ensure_java(logfn); launcher=dd/"Mindustry.sh"
    txt="#!/bin/bash\ncd \"$(dirname \"$0\")\"\n"+f'exec "{jc}" -jar "Mindustry.jar" "$@"\n'; launcher.write_text(txt,encoding="utf-8"); make_executable(launcher)
    create_desktop("mindustry-lliurex","Mindustry",f'"{launcher}"',"Mindustry - fabrica y tower defense",categories="Game;Strategy;"); make_symlink(launcher,"mindustry"); logfn("Mindustry instalado."); return True
def install_github_appimage(app,on_progress=None,logfn=log):
    spec=app["spec"]; logfn(f"{app['name']}: GitHub {spec['repo']}...")
    assets,tag=github_latest_assets(spec["repo"]); asset=None
    if spec.get("exact_name"): asset=pick_asset(assets,exact_name=spec["exact_name"])
    if not asset: asset=pick_asset(assets,must_contain=spec.get("contains",[]),must_end=spec.get("ends",[".AppImage"]),not_contain=spec.get("not_contains",["aarch64","arm","arm64"]))
    if not asset: raise RuntimeError(f"No AppImage para {app['name']}")
    logfn(f"  Version {tag} - {asset['name']}"); dest=BASE/spec["filename"]; download_with_progress(asset["browser_download_url"],dest,on_progress); make_executable(dest)
    create_desktop(spec.get("desktop_id",app["id"]),app["name"],f'"{dest}"',app["desc"],categories=spec.get("categories","Game;"))
    if spec.get("link"): make_symlink(dest,spec["link"])
    logfn(f"{app['name']} instalado."); return True
def install_flatpak_app(app,on_progress=None,logfn=log):
    fid=app["spec"]["flatpak_id"]; logfn(f"{app['name']}: Flatpak --user {fid}...")
    if not shutil.which("flatpak"): raise RuntimeError("Flatpak no instalado. Instalalo desde LliureX Store con cuenta admin.")
    if on_progress: on_progress(10,100)
    try: subprocess.run(["flatpak","remote-add","--user","--if-not-exists","flathub","https://dl.flathub.org/repo/flathub.flatpakrepo"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    except Exception as e: logfn(f"  Aviso Flathub: {e}")
    logfn("  Descargando desde Flathub, puede tardar la primera vez...")
    run_cmd(["flatpak","install","--user","-y","flathub",fid],logfn)
    if on_progress: on_progress(100,100)
    logfn(f"{app['name']} instalado."); return True
def install_direct_tar(app,on_progress=None,logfn=log):
    spec=app["spec"]; logfn(f"{app['name']}: descargando {spec['url']}...")
    tmp=TMP_DIR/spec.get("archive_name",f"{app['id']}.tar"); download_with_progress(spec["url"],tmp,on_progress)
    ex=TMP_DIR/f"{app['id']}_extract"
    if ex.exists(): shutil.rmtree(ex)
    ex.mkdir(parents=True,exist_ok=True); extract_archive(tmp,ex)
    found=list(ex.rglob(spec["binary_name"]))
    if not found: raise RuntimeError(f"No se encontro {spec['binary_name']}")
    found.sort(key=lambda p: len(p.parts)); binary=found[0]; dest_folder=BASE/spec["dest_folder"]
    if dest_folder.exists(): shutil.rmtree(dest_folder)
    shutil.copytree(binary.parent,dest_folder); db=dest_folder/spec["binary_name"]; make_executable(db)
    create_desktop(spec.get("desktop_id",app["id"]),app["name"],f'"{db}"',app["desc"],categories=spec.get("categories","Network;"))
    if spec.get("link"): make_symlink(db,spec["link"])
    logfn(f"{app['name']} instalado."); return True
def install_github_zip(app,on_progress=None,logfn=log):
    spec=app["spec"]; logfn(f"{app['name']}: GitHub {spec['repo']}...")
    assets,tag=github_latest_assets(spec["repo"]); asset=pick_asset(assets,must_contain=spec.get("contains",[]),must_end=spec.get("ends",[".zip"]),not_contain=spec.get("not_contains",["aarch64","arm"]))
    if not asset: raise RuntimeError("No ZIP")
    logfn(f"  Version {tag} - {asset['name']}"); tmp=TMP_DIR/f"{app['id']}.zip"; download_with_progress(asset["browser_download_url"],tmp,on_progress)
    dest_folder=BASE/spec["dest_folder"]
    if dest_folder.exists(): shutil.rmtree(dest_folder)
    dest_folder.mkdir(parents=True,exist_ok=True); extract_archive(tmp,dest_folder)
    cands=[p for p in dest_folder.rglob("Godot*") if p.is_file() and "linux" in p.name]
    if not cands: cands=[p for p in dest_folder.rglob("*") if p.is_file() and p.name.startswith("Godot")]
    if not cands: raise RuntimeError("No binario Godot")
    b=cands[0]; make_executable(b); create_desktop(spec.get("desktop_id",app["id"]),app["name"],f'"{b}"',app["desc"],categories="Development;Game;")
    if spec.get("link"): make_symlink(b,spec["link"])
    logfn(f"{app['name']} instalado."); return True

def install_github_jar(app,on_progress=None,logfn=log):
    spec=app["spec"]; logfn(f"{app['name']}: GitHub {spec['repo']} (JAR)...")
    try:
        assets,tag=github_latest_assets(spec["repo"]); a=pick_asset(assets,must_end=[spec.get("jar_name",".jar")])
        url=a["browser_download_url"] if a else f"https://github.com/{spec['repo']}/releases/latest/download/{spec.get('jar_name','Mindustry.jar')}"
        if a: logfn(f"  Version {tag} - {a['name']}")
    except Exception as e:
        logfn(f"  Aviso GitHub API: {e}, usando latest/download")
        url=f"https://github.com/{spec['repo']}/releases/latest/download/{spec.get('jar_name','Mindustry.jar')}"
    dd=BASE/spec["dest_folder"]; dd.mkdir(parents=True,exist_ok=True); jar=dd/spec.get("jar_name","Mindustry.jar")
    download_with_progress(url,jar,on_progress)
    jc=ensure_java(logfn) if spec.get("needs_java",True) else "java"
    launcher=dd/spec.get("launcher_name","Mindustry.sh")
    txt_launcher="#!/bin/bash\ncd \"$(dirname \"$0\")\"\n"+f'exec "{jc}" -jar "{spec.get("jar_name","Mindustry.jar")}" "$@"\n'
    launcher.write_text(txt_launcher,encoding="utf-8"); make_executable(launcher)
    create_desktop(spec.get("desktop_id",app["id"]),app["name"],f'"{launcher}"',app["desc"],categories=spec.get("categories","Game;"))
    if spec.get("link"): make_symlink(launcher,spec["link"])
    logfn(f"{app['name']} instalado."); return True
def check_github_jar(app):
    spec=app["spec"]; folder=BASE/spec["dest_folder"]
    if not folder.exists(): return False
    return (folder/spec.get("jar_name","Mindustry.jar")).exists()
def _delete_desktop_and_link(app):
    spec=app.get("spec",{})
    did=spec.get("desktop_id",app["id"])
    try:
        f=DESKTOP_DIR/f"{did}.desktop"
        if f.exists(): f.unlink()
    except Exception: pass
    link=spec.get("link")
    if link:
        try:
            l=BIN_DIR/link
            if l.is_symlink() or l.exists(): l.unlink()
        except Exception: pass
def uninstall_flatpak_app(app,logfn=log):
    fid=app["spec"]["flatpak_id"]; logfn(f"{app['name']}: desinstalando Flatpak {fid}...")
    if not shutil.which("flatpak"): raise RuntimeError("Flatpak no instalado")
    run_cmd(["flatpak","uninstall","--user","-y",fid],logfn); logfn(f"{app['name']} desinstalado."); return True
def uninstall_file_app(app,logfn=log):
    fn=app["spec"]["filename"]; f=BASE/fn; logfn(f"{app['name']}: borrando {fn}...")
    if f.exists(): f.unlink()
    _delete_desktop_and_link(app); logfn(f"{app['name']} desinstalado."); return True
def uninstall_folder_app(app,logfn=log):
    folder=BASE/app["spec"]["dest_folder"]; logfn(f"{app['name']}: borrando carpeta {folder}...")
    if folder.exists(): shutil.rmtree(folder)
    _delete_desktop_and_link(app); logfn(f"{app['name']} desinstalado."); return True
def dispatch_uninstall(app,logfn=log):
    k=app["kind"]
    if k=="flatpak": return uninstall_flatpak_app(app,logfn)
    if k=="github_appimage": return uninstall_file_app(app,logfn)
    if k=="direct_appimage": return uninstall_file_app(app,logfn)
    if k in ("direct_tar","github_zip","github_jar"): return uninstall_folder_app(app,logfn)
    if k=="custom":
        # custom antiguos: artcraft=file, steam/discord/mindustry=folder
        if app["id"]=="artcraft":
            return uninstall_file_app({"id":"artcraft","spec":{"filename":"ArtCraft-Launcher.AppImage","desktop_id":"artcraft-launcher","link":"artcraft-launcher"}},logfn)
        folder_map={"steam":"Steam","discord":"Discord","mindustry":"Mindustry"}
        return uninstall_folder_app({"id":app["id"],"spec":{"dest_folder":folder_map.get(app["id"],app["id"]),"desktop_id":app["id"],"link":app["id"]}},logfn)
    raise RuntimeError(f"Desinstalar no soportado: {k}")
def parse_version(v):
    try:
        parts=[]
        for x in str(v).strip().split("."):
            num="".join(ch for ch in x if ch.isdigit())
            parts.append(int(num) if num else 0)
        return tuple(parts)
    except Exception: return (0,)
def fetch_remote_catalog():
    for url in CATALOG_URLS:
        try:
            req=urllib.request.Request(url,headers=HEADERS)
            with build_proxy_opener().open(req,timeout=15) as r:
                data=json.loads(r.read().decode())
            if not isinstance(data,dict) or "apps" not in data or not isinstance(data["apps"],list):
                continue
            # validar minimo
            ok=True
            for a in data["apps"]:
                if not isinstance(a,dict) or "id" not in a or "kind" not in a or "spec" not in a: ok=False; break
            if not ok: continue
            return data,url
        except Exception as e:
            log(f"  Catalogo remoto {url} fallo: {e}")
            continue
    return None,None
def catalog_apps_to_internal(remote_apps):
    out=[]
    for a in remote_apps:
        out.append({
            "id":a["id"],"name":a.get("name",a["id"]),"desc":a.get("desc",""),"size":a.get("size",""),"category":a.get("category","Utilidades"),"method":a.get("method",""),"kind":a["kind"],"spec":a.get("spec",{}),
            "icon_emoji":a.get("icon_emoji",""),"featured":bool(a.get("featured",False)),
        })
    return out


# --- v5: favoritos, Flathub info, export/import ---
FAV_FILE=Path.home()/".cache"/"lliurex-ninite"/"favoritos.json"
FLATHUB_CACHE_DIR=Path.home()/".cache"/"lliurex-ninite"/"flathub"
def load_favoritos():
    try:
        if FAV_FILE.exists(): return set(json.loads(FAV_FILE.read_text(encoding="utf-8")))
    except Exception: pass
    return set()
def save_favoritos(favs):
    try:
        FAV_FILE.parent.mkdir(parents=True,exist_ok=True)
        FAV_FILE.write_text(json.dumps(sorted(list(favs)),ensure_ascii=False,indent=2),encoding="utf-8")
    except Exception as e: log(f"  Favoritos no guardados: {e}")
def get_flathub_info(flatpak_id):
    """Devuelve info de Flathub (icono, capturas, web, descripcion) con cache. Solo para ficha."""
    try: FLATHUB_CACHE_DIR.mkdir(parents=True,exist_ok=True)
    except Exception: pass
    cache=FLATHUB_CACHE_DIR/f"{flatpak_id}.json"
    try:
        if cache.exists():
            import time as _t
            if _t.time()-cache.stat().st_mtime < 7*24*3600:
                return json.loads(cache.read_text(encoding="utf-8"))
    except Exception: pass
    try:
        url=f"https://flathub.org/api/v2/appstream/{flatpak_id}"
        req=urllib.request.Request(url,headers=HEADERS)
        with build_proxy_opener().open(req,timeout=15) as r: data=json.loads(r.read().decode())
        try: cache.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
        except Exception: pass
        return data
    except Exception as e:
        log(f"  Flathub info {flatpak_id} fallo: {e}"); return {}
def flathub_page_url(flatpak_id): return f"https://flathub.org/apps/{flatpak_id}"
def github_page_url(repo): return f"https://github.com/{repo}"
def app_homepage(app):
    spec=app.get("spec",{})
    if app["kind"]=="flatpak": return flathub_page_url(spec.get("flatpak_id",""))
    if "repo" in spec: return github_page_url(spec["repo"])
    if "url" in spec: return spec["url"]
    return ""


def install_direct_appimage(app,on_progress=None,logfn=log):
    spec=app["spec"]; logfn(f"{app['name']}: descargando AppImage directa {spec['url']}...")
    dest=BASE/spec["filename"]; download_with_progress(spec["url"],dest,on_progress); make_executable(dest)
    create_desktop(spec.get("desktop_id",app["id"]),app["name"],f'"{dest}"',app["desc"],categories=spec.get("categories","Utility;"))
    if spec.get("link"): make_symlink(dest,spec["link"])
    logfn(f"{app['name']} instalado."); return True
def check_direct_appimage(app):
    return (BASE/app["spec"]["filename"]).exists()
def dispatch_install(app,on_progress=None,logfn=log):
    k=app["kind"]
    if k=="custom": return app["func"](on_progress=on_progress,logfn=logfn)
    if k=="github_appimage": return install_github_appimage(app,on_progress,logfn)
    if k=="flatpak": return install_flatpak_app(app,on_progress,logfn)
    if k=="direct_tar": return install_direct_tar(app,on_progress,logfn)
    if k=="github_zip": return install_github_zip(app,on_progress,logfn)
    if k=="github_jar": return install_github_jar(app,on_progress,logfn)
    if k=="direct_appimage": return install_direct_appimage(app,on_progress,logfn)
    raise RuntimeError(k)
def dispatch_check(app):
    k=app["kind"]
    if k=="custom": return app["check"]()
    if k=="github_appimage": return check_appimage_file(app["spec"]["filename"])
    if k=="flatpak": return check_flatpak_app(app["spec"]["flatpak_id"])
    if k=="direct_tar": return check_tar_binary(app["spec"]["dest_folder"],app["spec"]["binary_name"])
    if k=="github_zip": return check_godot()
    if k=="github_jar": return check_github_jar(app)
    if k=="direct_appimage": return check_direct_appimage(app)
    return False
# Helpers para catalogo compacto
def FP(i,n,d,c,fid):
    return {"id":i,"name":n,"desc":d,"size":"Flatpak --user","category":c,"method":"Flatpak","kind":"flatpak","spec":{"flatpak_id":fid}}
def GH(i,n,d,c,repo,fn,desk,link,cat="Game;"):
    return {"id":i,"name":n,"desc":d,"size":"AppImage","category":c,"method":"AppImage","kind":"github_appimage","spec":{"repo":repo,"contains":["Linux"] if "Prism" in n else ["linux"],"ends":[".AppImage"],"filename":fn,"desktop_id":desk,"link":link,"categories":cat}}
def GH_EXACT(i,n,d,c,repo,exact,fn,desk,link):
    return {"id":i,"name":n,"desc":d,"size":"AppImage","category":c,"method":"AppImage","kind":"github_appimage","spec":{"repo":repo,"exact_name":exact,"filename":fn,"desktop_id":desk,"link":link,"categories":"Game;"}}
def CUST(i,n,d,c,func,chk,method="Tar.gz",size="Tar.gz"):
    return {"id":i,"name":n,"desc":d,"size":size,"category":c,"method":method,"kind":"custom","func":func,"check":chk}
def TAR(i,n,d,c,url,arch,binname,folder,desk,link,cat="Network;"):
    return {"id":i,"name":n,"desc":d,"size":"Tar oficial","category":c,"method":"Tar oficial","kind":"direct_tar","spec":{"url":url,"archive_name":arch,"binary_name":binname,"dest_folder":folder,"desktop_id":desk,"link":link,"categories":cat}}
EMBEDDED_APPS=[
 CUST("artcraft","ArtCraft Launcher","Suite creativa libre: foto, vector, video, PDF, docs.","Juegos",install_artcraft,check_artcraft,"AppImage","~90 MB - AppImage"),
 CUST("steam","Steam","Tu biblioteca de juegos. Cliente oficial de Valve.","Juegos",install_steam,check_steam,"Tar.gz Valve","~20 MB + runtime"),
 CUST("mindustry","Mindustry","Fabrica + tower defense. Incluye Java portable si no tienes.","Juegos",install_mindustry,check_mindustry,"JAR + Java","~70 MB + Java"),
 GH("prism","Prism Launcher","Launcher de Minecraft Java. Mods, instancias.","Juegos","PrismLauncher/PrismLauncher","Prism-Launcher.AppImage","prismlauncher","prismlauncher"),
 GH("heroic","Heroic Games Launcher","Epic, GOG y Amazon Games en Linux.","Juegos","Heroic-Games-Launcher/HeroicGamesLauncher","Heroic.AppImage","heroic","heroic"),
 GH_EXACT("osu","osu!lazer","Juego de ritmo. Miles de mapas.","Juegos","ppy/osu","osu.AppImage","osu.AppImage","osu","osu"),
 FP("luanti","Luanti (Minetest)","Minecraft libre. Mundos, mods y multijugador.","Juegos","org.luanti.Luanti"),
 FP("retroarch","RetroArch","Emulador todo en uno: NES, SNES, Game Boy, PS1...","Juegos","org.libretro.RetroArch"),
 FP("supertuxkart","SuperTuxKart","Carreras de karts libre, como Mario Kart.","Juegos","net.supertuxkart.SuperTuxKart"),
 FP("lutris","Lutris","Centro de juegos libre.","Juegos","net.lutris.Lutris"),
 FP("bottles","Bottles","Corre apps y juegos de Windows con Wine, sin lios.","Juegos","com.usebottles.bottles"),
 FP("protonup","ProtonUp-Qt","Gestiona Proton y GE para Steam.","Juegos","net.davidotek.pupgui2"),
 FP("itch","Itch.io","Tienda de juegos indie.","Juegos","io.itch.itch"),
 FP("minigalaxy","Minigalaxy","Cliente GOG para Linux.","Juegos","io.github.sharkwouter.Minigalaxy"),
 FP("cartridges","Cartridges","Organiza tu biblioteca de juegos.","Juegos","hu.kramo.Cartridges"),
 FP("wesnoth","Batalla por Wesnoth","Estrategia por turnos legendaria.","Juegos","org.wesnoth.Wesnoth"),
 FP("openttd","OpenTTD","Transport Tycoon libre. Construye tu imperio.","Juegos","org.openttd.OpenTTD"),
 FP("supertux","SuperTux","Plataformas 2D clasico.","Juegos","org.supertuxproject.SuperTux"),
 FP("xonotic","Xonotic","FPS arena libre, frenetico.","Juegos","org.xonotic.Xonotic"),
 FP("dolphin","Dolphin Emulator","Emulador GameCube y Wii.","Juegos","org.DolphinEmu.dolphin-emu"),
 FP("pcsx2","PCSX2","Emulador PS2.","Juegos","net.pcsx2.PCSX2"),
 FP("ppsspp","PPSSPP","Emulador PSP.","Juegos","org.ppsspp.PPSSPP"),
 FP("mgba","mGBA","Emulador Game Boy Advance.","Juegos","io.mgba.mGBA"),
 FP("scummvm","ScummVM","Aventuras clasicas: Monkey Island, etc.","Juegos","org.scummvm.ScummVM"),
 CUST("discord","Discord","Chat de voz, video y texto.","Comunicacion",install_discord,check_discord,"Tar.gz","~170 MB - Tar.gz"),
 TAR("telegram","Telegram Desktop","Mensajeria rapida y canales. Oficial portable.","Comunicacion","https://telegram.org/dl/desktop/linux","telegram.tar.xz","Telegram","Telegram","telegram-lliurex","telegram","Network;Chat;"),
 FP("signal","Signal","Mensajeria privada y cifrada.","Comunicacion","org.signal.Signal"),
 FP("zoom","Zoom","Videollamadas para clase.","Comunicacion","us.zoom.Zoom"),
 FP("zapzap","WhatsApp (ZapZap)","WhatsApp en escritorio, no oficial. Escanea QR.","Comunicacion","com.rtosta.zapzap"),
 FP("element","Element","Chat Matrix, alternativo a Discord.","Comunicacion","im.riot.Riot"),
 FP("deltachat","Delta Chat","Chat usando tu correo, como WhatsApp.","Comunicacion","chat.delta.desktop"),
 FP("caprine","Messenger (Caprine)","Facebook Messenger en escritorio.","Comunicacion","com.sindresorhus.Caprine"),
 FP("ferdium","Ferdium","Todos tus chats en una app.","Comunicacion","org.ferdium.Ferdium"),
 FP("vesktop","Vesktop","Discord mejorado con Vencord.","Comunicacion","dev.vencord.Vesktop"),
 FP("gimp","GIMP","Editor de fotos libre, el Photoshop gratis.","Creatividad","org.gimp.GIMP"),
 FP("krita","Krita","Pintura digital y comic.","Creatividad","org.kde.krita"),
 FP("blender","Blender","3D profesional: modelado, animacion.","Creatividad","org.blender.Blender"),
 FP("inkscape","Inkscape","Vectorial: logos, carteles, SVG.","Creatividad","org.inkscape.Inkscape"),
 FP("kdenlive","Kdenlive","Editor de video para YouTube / clase.","Creatividad","org.kde.kdenlive"),
 FP("darktable","Darktable","Revela fotos RAW como Lightroom.","Creatividad","org.darktable.Darktable"),
 FP("pinta","Pinta","Paint facil para editar rapido.","Creatividad","com.github.PintaProject.Pinta"),
 FP("mypaint","MyPaint","Pintura libre con pinceles.","Creatividad","org.mypaint.MyPaint"),
 FP("libresprite","LibreSprite","Pixel art y sprites para juegos.","Creatividad","com.github.libresprite.LibreSprite"),
 FP("pencil2d","Pencil2D","Animacion 2D dibujada a mano.","Creatividad","org.pencil2d.Pencil2D"),
 FP("freecad","FreeCAD","CAD 3D para disenar piezas.","Creatividad","org.freecad.FreeCAD"),
 FP("openscad","OpenSCAD","CAD programable, para imprimir en 3D.","Creatividad","org.openscad.OpenSCAD"),
 FP("scribus","Scribus","Maquetacion: revistas, carteles.","Creatividad","net.scribus.Scribus"),
 FP("upscayl","Upscayl","Mejora fotos con IA, sin nube.","Creatividad","org.upscayl.Upscayl"),
 TAR("vscode","Visual Studio Code","El editor de codigo mas usado.","Desarrollo","https://code.visualstudio.com/sha/download?build=stable&os=linux-x64","vscode.tar.gz","code","VSCode","vscode-lliurex","code","Development;"),
 {"id":"godot","name":"Godot Engine","desc":"Motor de videojuegos open source.","size":"~80 MB - ZIP","category":"Desarrollo","method":"ZIP GitHub","kind":"github_zip","spec":{"repo":"godotengine/godot","contains":["linux","x86_64"],"ends":[".zip"],"dest_folder":"Godot","desktop_id":"godot","link":"godot"}},
 FP("vscodium","VSCodium","VS Code libre, sin telemetria.","Desarrollo","com.vscodium.codium"),
 FP("geany","Geany","Editor ligero y rapido.","Desarrollo","org.geany.Geany"),
 FP("kate","Kate","Editor avanzado de KDE.","Desarrollo","org.kde.kate"),
 FP("pycharm","PyCharm Community","IDE Python profesional.","Desarrollo","com.jetbrains.PyCharm-Community"),
 FP("intellij","IntelliJ IDEA Community","IDE Java.","Desarrollo","com.jetbrains.IntelliJ-IDEA-Community"),
 FP("androidstudio","Android Studio","Crea apps Android.","Desarrollo","com.google.AndroidStudio"),
 FP("arduino","Arduino IDE","Programa tu Arduino / ESP32.","Desarrollo","cc.arduino.IDE2"),
 FP("thonny","Thonny","Python para empezar, super facil.","Desarrollo","org.thonny.Thonny"),
 FP("scratch","Scratch","Programa con bloques, para empezar.","Desarrollo","edu.mit.Scratch"),
 FP("githubdesktop","GitHub Desktop","Git con botones, sin terminal.","Desarrollo","io.github.shiftey.Desktop"),
 FP("postman","Postman","Probar APIs.","Desarrollo","com.getpostman.Postman"),
 FP("dbeaver","DBeaver","Bases de datos con interfaz.","Desarrollo","io.dbeaver.DBeaverCommunity"),
 FP("vlc","VLC","Reproduce TODO: video, musica, DVD.","Multimedia","org.videolan.VLC"),
 FP("obs","OBS Studio","Graba pantalla y directos.","Multimedia","com.obsproject.Studio"),
 FP("audacity","Audacity","Editor de audio: podcast y musica.","Multimedia","org.audacityteam.Audacity"),
 FP("spotify","Spotify","Musica y podcasts.","Multimedia","com.spotify.Client"),
 FP("stremio","Stremio","Pelis y series, tu centro multimedia.","Multimedia","com.stremio.Stremio"),
 FP("freetube","FreeTube","YouTube privado, sin anuncios ni rastreo.","Multimedia","io.freetubeapp.FreeTube"),
 FP("parabolic","Parabolic","Descargar videos de YouTube.","Multimedia","org.nickvision.tubeconverter"),
 FP("handbrake","HandBrake","Convertir videos a MP4, etc.","Multimedia","fr.handbrake.ghb"),
 FP("shotcut","Shotcut","Editor de video sencillo.","Multimedia","org.shotcut.Shotcut"),
 FP("lmms","LMMS","Haz musica: beats y canciones.","Multimedia","io.lmms.LMMS"),
 FP("musescore","MuseScore","Escribe partituras.","Multimedia","org.musescore.MuseScore"),
 FP("strawberry","Strawberry","Reproductor de musica.","Multimedia","org.strawberrymusicplayer.strawberry"),
 FP("haruna","Haruna","Reproductor de video bonito.","Multimedia","org.kde.haruna"),
 FP("jellyfin","Jellyfin","Tu Netflix casero.","Multimedia","com.github.iwalton3.jellyfin-media-player"),
 FP("libreoffice","LibreOffice","Writer, Calc, Impress. Office gratis.","Oficina y Estudio","org.libreoffice.LibreOffice"),
 FP("thunderbird","Thunderbird","Correo, calendario y contactos.","Oficina y Estudio","org.mozilla.Thunderbird"),
 FP("onlyoffice","ONLYOFFICE","Office compatible 100% con Word / Excel.","Oficina y Estudio","org.onlyoffice.desktopeditors"),
 FP("joplin","Joplin","Notas y apuntes, sincroniza.","Oficina y Estudio","net.cozic.joplin_desktop"),
 FP("obsidian","Obsidian","Segundo cerebro: notas conectadas.","Oficina y Estudio","md.obsidian.Obsidian"),
 FP("logseq","Logseq","Notas conectadas, diario.","Oficina y Estudio","com.logseq.Logseq"),
 FP("xournal","Xournal++","Apuntes a mano, anota PDFs.","Oficina y Estudio","com.github.xournalpp.xournalpp"),
 FP("rnote","Rnote","Apuntes y dibujo a mano.","Oficina y Estudio","com.github.flxzt.rnote"),
 FP("pdfarranger","PDF Arranger","Unir, cortar y ordenar PDFs.","Oficina y Estudio","com.github.jeromerobert.pdfarranger"),
 FP("zotero","Zotero","Bibliografia para trabajos.","Oficina y Estudio","org.zotero.Zotero"),
 FP("anki","Anki","Flashcards para memorizar.","Oficina y Estudio","net.ankiweb.Anki"),
 FP("okular","Okular","Lector PDF y ebooks.","Oficina y Estudio","org.kde.okular"),
 FP("geogebra","GeoGebra","Mates: geometria, algebra, graficas.","Educacion","org.geogebra.GeoGebra"),
 FP("gcompris","GCompris","Juegos educativos para peques.","Educacion","org.kde.gcompris"),
 FP("tuxpaint","Tux Paint","Dibujar para peques.","Educacion","org.tuxpaint.Tuxpaint"),
 FP("stellarium","Stellarium","Planetario: estrellas y planetas.","Educacion","org.stellarium.Stellarium"),
 FP("kstars","KStars","Astronomia: mapa del cielo.","Educacion","org.kde.kstars"),
 FP("kalzium","Kalzium","Tabla periodica y quimica.","Educacion","org.kde.kalzium"),
 FP("kturtle","KTurtle","Aprende a programar con tortuga.","Educacion","org.kde.kturtle"),
 FP("kgeography","KGeography","Geografia: capitales y banderas.","Educacion","org.kde.kgeography"),
 FP("brave","Brave","Navegador con adblock integrado.","Internet","com.brave.Browser"),
 FP("chromium","Chromium","Chrome libre, sin Google.","Internet","org.chromium.Chromium"),
 FP("chrome","Google Chrome","El navegador mas usado.","Internet","com.google.Chrome"),
 FP("edge","Microsoft Edge","Navegador de Microsoft.","Internet","com.microsoft.Edge"),
 FP("librewolf","LibreWolf","Firefox privado, sin rastreo.","Internet","io.gitlab.librewolf-community"),
 FP("tor","Tor Browser","Navega anonimo.","Internet","org.torproject.torbrowser-launcher"),
 FP("qbittorrent","qBittorrent","Descargar torrents.","Internet","org.qbittorrent.qBittorrent"),
 FP("filezilla","FileZilla","Subir webs por FTP.","Internet","org.filezillaproject.Filezilla"),
 FP("keepassxc","KeePassXC","Guardia de contrasenas.","Utilidades","org.keepassxc.KeePassXC"),
 FP("bitwarden","Bitwarden","Contrasenas en la nube.","Utilidades","com.bitwarden.desktop"),
 FP("boxes","GNOME Boxes","Maquinas virtuales faciles.","Utilidades","org.gnome.Boxes"),
 FP("calibre","Calibre","Gestiona ebooks y Kindle.","Utilidades","com.calibre_ebook.calibre"),
 FP("foliate","Foliate","Leer ebooks bonito.","Utilidades","com.github.johnfactotum.Foliate"),
 FP("peazip","PeaZip","Comprimir y descomprimir todo.","Utilidades","io.github.peazip.PeaZip"),
 FP("flatseal","Flatseal","Permisos de apps Flatpak.","Utilidades","com.github.tchx84.Flatseal"),
 FP("warehouse","Warehouse","Gestiona tus Flatpaks.","Utilidades","io.github.flattool.Warehouse"),
]
CATEGORIES=["Todos","Juegos","Comunicacion","Creatividad","Desarrollo","Multimedia","Oficina y Estudio","Educacion","Internet","Utilidades"]
EMOJI={"Juegos":"🎮","Comunicacion":"💬","Creatividad":"🎨","Desarrollo":"💻","Multimedia":"🎬","Oficina y Estudio":"📚","Educacion":"🎓","Internet":"🌐","Utilidades":"🧰"}
FEATURED=["prism","stremio","gimp","vscode","zapzap","blender"]
PACKS={
 "🎮 Pack Juegos": "Juegos",
 "🎨 Pack Creatividad": "Creatividad",
 "💻 Pack Programar": "Desarrollo",
 "🎬 Pack Creador (video+musica)": None,
 "📚 Pack Clase": None,
 "🔥 Pack Top 10": None,
}
# --- Catalogo: remoto (GitHub) con fallback a integrado + cache ---
CACHE_FILE=Path.home()/".cache"/"lliurex-ninite"/"catalog.json"
def _load_catalog():
    # Devuelve (apps, version, fuente, datos_completos)
    embedded_apps=list(EMBEDDED_APPS)
    embedded_version=CATALOG_VERSION_EMBEDDED
    remote,url=fetch_remote_catalog()
    if remote:
        rv=str(remote.get("catalog_version",embedded_version))
        try:
            CACHE_FILE.parent.mkdir(parents=True,exist_ok=True)
            CACHE_FILE.write_text(json.dumps(remote,ensure_ascii=False,indent=2),encoding="utf-8")
        except Exception: pass
        if parse_version(rv) >= parse_version(embedded_version):
            apps=catalog_apps_to_internal(remote["apps"])
            return apps,rv,f"online ({url})",remote
        else:
            log(f"Catalogo remoto v{rv} es mas viejo que integrado v{embedded_version}, uso integrado")
            return embedded_apps,embedded_version,"integrado (remoto viejo)",{"catalog_version":embedded_version,"featured":[a['id'] for a in embedded_apps if a.get('featured')],"packs":{}}
    # sin internet: probar cache
    if CACHE_FILE.exists():
        try:
            cached=json.loads(CACHE_FILE.read_text(encoding="utf-8"))
            if "apps" in cached and isinstance(cached["apps"],list) and len(cached["apps"])>0:
                return catalog_apps_to_internal(cached["apps"]),str(cached.get("catalog_version",embedded_version)),"cache (sin internet)",cached
        except Exception as e: log(f"  Cache catalogo invalida: {e}")
    return embedded_apps,embedded_version,"offline (integrado)",{"catalog_version":embedded_version,"featured":[a['id'] for a in embedded_apps if a.get('featured')],"packs":{}}
APPS,CATALOG_VERSION,CATALOG_SOURCE,CATALOG_DATA=_load_catalog()
# Si el catalogo remoto trae featured/packs, usarlos
try:
    if CATALOG_DATA.get("featured"): FEATURED=list(CATALOG_DATA["featured"])
except Exception: pass
try:
    if CATALOG_DATA.get("categories"):
        _cats=["Todos"]+[c.get("id") or c.get("name") for c in CATALOG_DATA["categories"] if isinstance(c,dict)]
        if len(_cats)>2: CATEGORIES=_cats
        for c in CATALOG_DATA["categories"]:
            if isinstance(c,dict) and c.get("id") and c.get("emoji"): EMOJI[c["id"]]=c["emoji"]
except Exception: pass

def run_cli(selected_ids):
    print(f"\n{APP_NAME} v{VERSION} - modo terminal, SIN sudo\nCarpeta: {BASE}\nTotal: {len(APPS)} apps")
    for app in APPS:
        if app["id"] not in selected_ids: continue
        print(f"-> {app['name']} ...")
        try: dispatch_install(app,logfn=print)
        except Exception as e: print(f"ERROR {app['name']}: {e}")
    print("\nListo.")
def run_gui():
    try:
        import tkinter as tk
        from tkinter import ttk,messagebox,scrolledtext
    except ImportError:
        run_cli([a["id"] for a in APPS]); return
    root=tk.Tk(); root.title(f"{APP_NAME} v{VERSION} - Pseudo tienda LliureX - {len(APPS)} apps"); root.geometry("980x780"); root.minsize(820,640)
    style=ttk.Style()
    try: style.theme_use("clam")
    except Exception: pass
    header=tk.Frame(root,bg="#1a5fb4",padx=16,pady=12); header.pack(fill="x")
    tk.Label(header,text=f"🛍️  LliureX Store  •  Ninite  v{VERSION}",font=("Ubuntu",20,"bold"),bg="#1a5fb4",fg="white").pack(anchor="w")
    tk.Label(header,text=f"{len(APPS)} apps gratis • Juegos + apps populares • Marca, instala y listo. Sin sudo.",bg="#1a5fb4",fg="#dbeafe",wraplength=900,justify="left").pack(anchor="w",pady=(2,0))
    catalog_label=tk.Label(header,text=f"📦 Catálogo v{CATALOG_VERSION} • {CATALOG_SOURCE} • {CATALOG_URLS[0]}",bg="#1a5fb4",fg="#fde68a",font=("Ubuntu",9),wraplength=900,justify="left"); catalog_label.pack(anchor="w",pady=(2,0))
    _pr_now=get_proxy()
    proxy_label=tk.Label(header,text=f"🌐 Red: {'Proxy / otra IP: '+_pr_now if _pr_now else 'IP directa (sin proxy) - si el firewall bloquea juegos, pulsa Proxy'}",bg="#1a5fb4",fg="#fef9c3",font=("Ubuntu",9)); proxy_label.pack(anchor="w")
    def _config_proxy():
        from tkinter import simpledialog
        actual=get_proxy()
        nuevo=simpledialog.askstring("Proxy / Otra IP","Pega tu proxy (otra IP):\n\nEjemplos:\n  http://192.168.1.100:8080\n  http://usuario:pass@tu-vps:8080\n  socks5h://127.0.0.1:1080  (tunel SSH)\n\nVacio = IP directa.\nSi no tienes proxy, prueba: WARP / VPN o compartir movil.",initialvalue=actual)
        if nuevo is None: return
        nuevo=nuevo.strip()
        save_proxy(nuevo)
        globals()["CLI_PROXY"]=nuevo
        try: proxy_label.config(text=f"🌐 Red: {'Proxy / otra IP: '+nuevo if nuevo else 'IP directa (sin proxy)'}")
        except Exception: pass
        gui_log(f"Proxy cambiado a: {nuevo or 'IP directa'}")
        messagebox.showinfo("Proxy guardado",f"Proxy: {nuevo or 'IP directa'}\n\nSe usara en descargas y en flatpak.\nSi es SOCKS, la app usara curl.")
    tk.Button(header,text="🌐 Proxy / Otra IP",bg="#fef9c3",padx=8,pady=4,command=_config_proxy).pack(anchor="w",pady=(4,0))
    tk.Button(header,text="🧪 Probar si el firewall bloquea",bg="#dbeafe",padx=8,pady=4,command=lambda: threading.Thread(target=lambda: (gui_log("Probando red..."), test_red()),daemon=True).start()).pack(anchor="w",pady=(2,0))
    # Layout principal: sidebar + main
    main_paned=tk.PanedWindow(root,orient="horizontal",sashwidth=4); main_paned.pack(fill="both",expand=True)
    sidebar=tk.Frame(main_paned,bg="#f1f5f9",width=210,padx=10,pady=10); main_paned.add(sidebar,minsize=190)
    tk.Label(sidebar,text="CATEGORIAS",font=("Ubuntu",9,"bold"),bg="#f1f5f9",fg="#1a5fb4").pack(anchor="w",pady=(0,6))
    cat_var=tk.StringVar(value="Todos")
    favoritos=load_favoritos()
    # Categoria virtual Favoritos
    _cats_gui=list(CATEGORIES)
    if "Favoritos" not in _cats_gui: _cats_gui.insert(1,"Favoritos")
    cat_buttons={}
    def set_cat(c):
        cat_var.set(c); apply_filter()
    for cat in _cats_gui:
        n=len(favoritos) if cat=="Favoritos" else (len(APPS) if cat=="Todos" else sum(1 for a in APPS if a["category"]==cat))
        b=tk.Button(sidebar,text=f"{EMOJI.get(cat,'🛍️')}  {cat}  ({n})",anchor="w",bg="white",relief="groove",padx=8,pady=6,command=lambda c=cat: set_cat(c))
        b.pack(fill="x",pady=2); cat_buttons[cat]=b
    tk.Label(sidebar,text="PACKS RAPIDOS",font=("Ubuntu",9,"bold"),bg="#f1f5f9",fg="#1a5fb4").pack(anchor="w",pady=(14,6))
    def select_pack(name):
        if name=="🎮 Pack Juegos": sel_cat="Juegos"
        elif name=="🎨 Pack Creatividad": sel_cat="Creatividad"
        elif name=="💻 Pack Programar": sel_cat="Desarrollo"
        else: sel_cat=None
        if sel_cat:
            for a in APPS: vars_dict[a["id"]].set(a["category"]==sel_cat)
            cat_var.set(sel_cat)
        elif "Creador" in name:
            ids=["obs","kdenlive","audacity","lmms","shotcut","gimp"]
            for a in APPS: vars_dict[a["id"]].set(a["id"] in ids)
            cat_var.set("Todos")
        elif "Clase" in name:
            ids=["libreoffice","thunderbird","xournal","anki","geogebra","telegram","zoom","zotero"]
            for a in APPS: vars_dict[a["id"]].set(a["id"] in ids)
            cat_var.set("Todos")
        elif "Top 10" in name:
            ids=["prism","heroic","gimp","vscode","stremio","telegram","spotify","vlc","brave","libreoffice"]
            for a in APPS: vars_dict[a["id"]].set(a["id"] in ids)
            cat_var.set("Todos")
        update_count(); apply_filter()
    for pname in PACKS:
        tk.Button(sidebar,text=pname,anchor="w",bg="#dbeafe",relief="groove",padx=8,pady=5,command=lambda n=pname: select_pack(n)).pack(fill="x",pady=2)
    tk.Label(sidebar,text="Todo en ~/Aplicaciones/\nLliureX-Ninite/ o\nFlatpak --user",font=("Ubuntu",8),bg="#f1f5f9",fg="#64748b",justify="left").pack(anchor="w",pady=(16,0))
    right=tk.Frame(main_paned); main_paned.add(right)
    controls=tk.Frame(right,padx=12,pady=8); controls.pack(fill="x")
    tk.Label(controls,text="🔍 Buscar:",font=("Ubuntu",10,"bold")).pack(side="left")
    search_var=tk.StringVar(); tk.Entry(controls,textvariable=search_var,width=26).pack(side="left",padx=(6,10))
    sort_var=tk.StringVar(value="Nombre A-Z")
    ttk.Combobox(controls,textvariable=sort_var,values=["Nombre A-Z","Categoria","Instaladas primero"],state="readonly",width=18).pack(side="left",padx=(0,10))
    only_installed=tk.BooleanVar(value=False)
    tk.Checkbutton(controls,text="Solo instaladas",variable=only_installed,command=lambda: apply_filter()).pack(side="left")
    count_label=tk.Label(controls,text="",fg="#1a5fb4",font=("Ubuntu",10,"bold")); count_label.pack(side="right")
    # Destacados
    feat_frame=tk.Frame(right,bg="#fef3c7",padx=12,pady=8); feat_frame.pack(fill="x",padx=12,pady=(0,8))
    tk.Label(feat_frame,text="⭐ DESTACADOS DE LA SEMANA  —  pulsa AÑADIR para marcarlos:",font=("Ubuntu",9,"bold"),bg="#fef3c7",fg="#92400e").pack(anchor="w")
    feat_btns=tk.Frame(feat_frame,bg="#fef3c7"); feat_btns.pack(fill="x",pady=(4,0))
    # se llenara despues de vars_dict, placeholder
    main_outer=tk.Frame(right,padx=12); main_outer.pack(fill="both",expand=True)
    canvas=tk.Canvas(main_outer); scrollbar=ttk.Scrollbar(main_outer,orient="vertical",command=canvas.yview); scroll_frame=tk.Frame(canvas)
    scroll_frame.bind("<Configure>",lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0,0),window=scroll_frame,anchor="nw"); canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left",fill="both",expand=True); scrollbar.pack(side="right",fill="y")
    vars_dict={}; status_labels={}; card_frames={}
    # Orden para mostrar
    def sorted_apps():
        lst=list(APPS)
        if sort_var.get()=="Nombre A-Z": lst.sort(key=lambda a: a["name"].lower())
        elif sort_var.get()=="Categoria": lst.sort(key=lambda a: (a["category"],a["name"].lower()))
        elif sort_var.get()=="Instaladas primero": lst.sort(key=lambda a: (not dispatch_check(a),a["name"].lower()))
        return lst
    # Crear tarjetas en orden actual (se recrean al cambiar orden)
    def build_cards():
        for w in list(scroll_frame.children.values()): w.destroy()
        card_frames.clear(); status_labels.clear()
        for app in sorted_apps():
            card=tk.Frame(scroll_frame,relief="groove",borderwidth=1,padx=10,pady=8,bg="white"); card.pack(fill="x",pady=4); card_frames[app["id"]]=card
            var=vars_dict.get(app["id"])
            if var is None:
                var=tk.BooleanVar(value=False); vars_dict[app["id"]]=var
            top=tk.Frame(card,bg="white"); top.pack(fill="x")
            emoji=app.get("icon_emoji") or EMOJI.get(app["category"],"🛍️")
            tk.Checkbutton(top,text=f"{emoji}  {app['name']}",variable=var,font=("Ubuntu",11,"bold"),bg="white",command=lambda: update_count()).pack(side="left")
            # Favorito
            _fav_txt="❤️" if app["id"] in favoritos else "🤍"
            def _toggle_fav(a=app):
                if a["id"] in favoritos: favoritos.remove(a["id"])
                else: favoritos.add(a["id"])
                save_favoritos(favoritos); build_cards(); update_count()
            tk.Button(top,text=_fav_txt,font=("Ubuntu",9),bg="white",relief="flat",padx=2,command=_toggle_fav).pack(side="left",padx=(4,0))
            tk.Button(top,text="👁️ Ficha",font=("Ubuntu",8),bg="#e0e7ff",relief="groove",padx=4,command=lambda a=app: open_app_detail(a)).pack(side="left",padx=(6,0))
            badge_text="⭐ DESTACADO • GRATIS" if app["id"] in FEATURED else "GRATIS"
            tk.Label(top,text=badge_text,fg="#d97706" if app["id"] in FEATURED else "#1a5fb4",font=("Ubuntu",8,"bold"),bg="white").pack(side="left",padx=(8,0))
            tk.Label(top,text=f"{app['category']}  -  {app['method']}",fg="#64748b",font=("Ubuntu",8),bg="white").pack(side="left",padx=(8,0))
            try: inst=dispatch_check(app)
            except Exception: inst=False
            st=tk.Label(top,text="✅ Ya instalado" if inst else "No instalado",fg="#15803d" if inst else "#64748b",font=("Ubuntu",9),bg="white"); st.pack(side="right"); status_labels[app["id"]]=st
            if inst:
                tk.Button(top,text="🗑️ Desinstalar",font=("Ubuntu",8),bg="#fee2e2",relief="groove",padx=4,command=lambda a=app: uninstall_single(a)).pack(side="right",padx=(0,6))
            tk.Label(card,text=app["desc"],wraplength=640,justify="left",fg="#334155",bg="white").pack(anchor="w")
            tk.Label(card,text=app["size"],fg="#64748b",font=("Ubuntu",9),bg="white").pack(anchor="w")
        apply_filter()
    def update_count():
        n=sum(1 for v in vars_dict.values() if v.get()); count_label.config(text=f"{n} en la cesta")
    def apply_filter(*args):
        q=search_var.get().lower().strip(); cat=cat_var.get()
        for app in APPS:
            if app["id"] not in card_frames: continue
            show=True
            if cat=="Favoritos" and app["id"] not in favoritos: show=False
            elif cat!="Todos" and cat!="Favoritos" and app["category"]!=cat: show=False
            if q and q not in app["name"].lower() and q not in app["desc"].lower() and q not in app["category"].lower() and q not in " ".join(app.get("tags",[]) if isinstance(app.get("tags"),list) else []): show=False
            if only_installed.get():
                try: show=show and dispatch_check(app)
                except Exception: show=False
            if show: card_frames[app["id"]].pack(fill="x",pady=4)
            else: card_frames[app["id"]].pack_forget()
        # resaltar categoria activa
        for c,b in cat_buttons.items(): b.config(bg="#1a5fb4" if c==cat else "white",fg="white" if c==cat else "black")
    search_var.trace_add("write",apply_filter)
    sort_var.trace_add("write",lambda *a: build_cards())
    # Destacados botones
    for fid in FEATURED:
        app=next((a for a in APPS if a["id"]==fid),None)
        if not app: continue
        # asegurar var existe
        if fid not in vars_dict: vars_dict[fid]=tk.BooleanVar(value=False)
        b=tk.Button(feat_btns,text=f"+ {app['name']}",bg="white",relief="groove",padx=8,pady=4,command=lambda f=fid: (vars_dict[f].set(not vars_dict[f].get()),update_count()))
        b.pack(side="left",padx=4)
    tk.Button(feat_btns,text="Añadir todos los destacados",bg="#1a5fb4",fg="white",padx=8,pady=4,command=lambda: [vars_dict[f].set(True) for f in FEATURED] or update_count()).pack(side="left",padx=8)
    bottom=tk.Frame(right,padx=12,pady=8); bottom.pack(fill="x")
    progress=ttk.Progressbar(bottom,orient="horizontal",mode="determinate",length=100); progress.pack(fill="x",pady=(2,4))
    progress_label=tk.Label(bottom,text="Marca las apps que quieras y pulsa INSTALAR.",fg="#334155"); progress_label.pack(anchor="w")
    log_box=scrolledtext.ScrolledText(bottom,height=7,font=("Ubuntu Mono",9),bg="#0f172a",fg="#e2e8f0"); log_box.pack(fill="x",pady=6)
    def gui_log(m): log_box.insert("end",m+"\n"); log_box.see("end"); root.update_idletasks()
    def gui_progress(d,t):
        pct=int(d/t*100) if t else 0; progress["value"]=pct; progress_label.config(text=f"Descargando... {pct}%  ({d//1024//1024} / {t//1024//1024} MB)"); root.update_idletasks()
    def uninstall_single(app):
        if not messagebox.askyesno("Desinstalar",f"¿Desinstalar {app['name']}?"):
            return
        def worker():
            try:
                gui_log(f"\n=== Desinstalando {app['name']} ===")
                dispatch_uninstall(app,logfn=gui_log)
                gui_log("Desinstalado.")
            except Exception as e: gui_log(f"ERROR desinstalando {app['name']}: {e}")
            try:
                if app["id"] in status_labels: status_labels[app["id"]].config(text="No instalado",fg="#64748b")
            except Exception: pass
            build_cards()
        threading.Thread(target=worker,daemon=True).start()
    def do_uninstall_selected():
        sel=[a for a in APPS if vars_dict[a["id"]].get()]
        if not sel: messagebox.showwarning("Cesta vacia","Marca las apps a desinstalar."); return
        if not messagebox.askyesno("Desinstalar cesta",f"¿Desinstalar {len(sel)} apps marcadas?"): return
        def worker():
            install_btn.config(state="disabled")
            for app in sel:
                gui_log(f"\n=== Desinstalando {app['name']} ===")
                try: dispatch_uninstall(app,logfn=gui_log)
                except Exception as e: gui_log(f"ERROR {app['name']}: {e}")
            gui_log("\nDesinstalacion terminada."); install_btn.config(state="normal"); build_cards(); messagebox.showinfo("Listo","Desinstalacion terminada.")
        threading.Thread(target=worker,daemon=True).start()
    def do_update_all():
        if not messagebox.askyesno("Actualizar todo","¿Actualizar todas las apps instaladas?\nFlatpak: flatpak update --user\nAppImage/Tar/JAR: re-descargar ultima version de las que ya tienes."): return
        def worker():
            install_btn.config(state="disabled"); gui_log("\n=== ACTUALIZAR TODO ===")
            # 1) Flatpak
            installed_flat=[a for a in APPS if a["kind"]=="flatpak" and dispatch_check(a)]
            if installed_flat and shutil.which("flatpak"):
                gui_log(f"Flatpak: actualizando {len(installed_flat)} apps...")
                try: run_cmd(["flatpak","update","--user","-y"],gui_log); gui_log("Flatpak actualizado.")
                except Exception as e: gui_log(f"ERROR flatpak update: {e}")
            # 2) No-Flatpak instaladas: reinstalar (descarga ultima)
            installed_other=[a for a in APPS if a["kind"]!="flatpak" and dispatch_check(a)]
            for app in installed_other:
                gui_log(f"\n--- Reinstalando {app['name']} (ultima version) ---")
                try: dispatch_install(app,on_progress=gui_progress,logfn=gui_log)
                except Exception as e: gui_log(f"ERROR {app['name']}: {e}")
            gui_log("\nActualizacion terminada."); install_btn.config(state="normal"); build_cards(); messagebox.showinfo("Listo","Actualizacion terminada.")
        threading.Thread(target=worker,daemon=True).start()
    def do_check_updates():
        def worker():
            gui_log("\n=== COMPROBAR ACTUALIZACIONES ===")
            gui_log(f"Catalogo local: v{CATALOG_VERSION} ({CATALOG_SOURCE})")
            remote,url=fetch_remote_catalog()
            if remote:
                rv=str(remote.get("catalog_version",CATALOG_VERSION))
                gui_log(f"Catalogo en GitHub: v{rv} ({url})")
                if parse_version(rv) > parse_version(CATALOG_VERSION):
                    gui_log(f"⚠️ Hay catalogo nuevo v{rv}. Pulsa 'Actualizar catálogo'.")
                    messagebox.showinfo("Catalogo nuevo",f"Hay catalogo nuevo v{rv}.\nPulsa 'Actualizar catálogo' para cargarlo.")
                else:
                    gui_log("Catalogo al dia.")
            else:
                gui_log("Sin internet: no se pudo comprobar el catalogo. Uso cache/integrado.")
            # Flatpak dry-run
            if shutil.which("flatpak"):
                gui_log("Flatpak: comprobando actualizaciones disponibles...")
                try:
                    r=subprocess.run(["flatpak","update","--user","--dry-run"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60)
                    out=(r.stdout or "").strip()
                    gui_log(out[:2000] if out else "Flatpak: todo al dia (o sin salida).")
                except Exception as e: gui_log(f"Flatpak check: {e}")
            installed=[a for a in APPS if dispatch_check(a)]
            gui_log(f"Instaladas: {len(installed)}/{len(APPS)}")
            messagebox.showinfo("Comprobar actualizaciones",f"Catalogo local v{CATALOG_VERSION}\nInstaladas: {len(installed)}/{len(APPS)}\nMira el registro para el detalle de Flatpak.")
        threading.Thread(target=worker,daemon=True).start()
    def do_refresh_catalog():
        def worker():
            gui_log("\n=== ACTUALIZAR CATÁLOGO ===")
            remote,url=fetch_remote_catalog()
            if not remote:
                gui_log("No se pudo descargar el catalogo. Revisa internet o el repo."); messagebox.showwarning("Sin catalogo","No se pudo descargar. Sigo con el actual."); return
            global APPS,CATALOG_VERSION,CATALOG_SOURCE,CATALOG_DATA,FEATURED
            rv=str(remote.get("catalog_version",CATALOG_VERSION))
            APPS=catalog_apps_to_internal(remote["apps"]); CATALOG_VERSION=rv; CATALOG_SOURCE=f"online ({url})"; CATALOG_DATA=remote
            try:
                if remote.get("featured"): FEATURED=list(remote["featured"])
            except Exception: pass
            try: CACHE_FILE.parent.mkdir(parents=True,exist_ok=True); CACHE_FILE.write_text(json.dumps(remote,ensure_ascii=False,indent=2),encoding="utf-8")
            except Exception: pass
            catalog_label.config(text=f"📦 Catálogo v{CATALOG_VERSION} • {CATALOG_SOURCE} • {url}")
            root.title(f"{APP_NAME} v{VERSION} - Pseudo tienda LliureX - {len(APPS)} apps - Catálogo v{CATALOG_VERSION}")
            gui_log(f"Catalogo actualizado a v{rv} con {len(APPS)} apps.")
            # limpiar vars de apps que ya no existen y reconstruir
            for k in list(vars_dict.keys()):
                if k not in [a['id'] for a in APPS]: vars_dict.pop(k,None)
            build_cards(); update_count(); messagebox.showinfo("Catalogo",f"Catalogo actualizado a v{rv} ({len(APPS)} apps).")
        threading.Thread(target=worker,daemon=True).start()
    def open_app_detail(app):
        win=tk.Toplevel(root); win.title(f"{app['name']} - Ficha"); win.geometry("560x620"); win.transient(root)
        tk.Label(win,text=f"{app.get('icon_emoji') or EMOJI.get(app['category'],'🛍️')}  {app['name']}",font=("Ubuntu",16,"bold"),wraplength=520,justify="left").pack(anchor="w",padx=16,pady=(12,4))
        tk.Label(win,text=f"{app['category']}  •  {app['method']}  •  {app['size']}",fg="#64748b").pack(anchor="w",padx=16)
        tk.Label(win,text=app["desc"],wraplength=520,justify="left",font=("Ubuntu",11)).pack(anchor="w",padx=16,pady=8)
        try:
            _inst=dispatch_check(app); tk.Label(win,text="✅ Ya instalado" if _inst else "No instalado",fg="#15803d" if _inst else "#64748b",font=("Ubuntu",10,"bold")).pack(anchor="w",padx=16)
        except Exception: pass
        if app.get("tags"): tk.Label(win,text="Tags: "+", ".join(app["tags"]),fg="#64748b",wraplength=520,justify="left").pack(anchor="w",padx=16,pady=4)
        spec=app.get("spec",{})
        if spec.get("flatpak_id"): tk.Label(win,text=f"Flatpak ID: {spec['flatpak_id']}",font=("Ubuntu Mono",9),fg="#334155").pack(anchor="w",padx=16)
        if spec.get("repo"): tk.Label(win,text=f"GitHub: {spec['repo']}",font=("Ubuntu Mono",9),fg="#334155").pack(anchor="w",padx=16)
        if spec.get("url"): tk.Label(win,text=f"URL: {spec['url']}",font=("Ubuntu Mono",9),fg="#334155",wraplength=520,justify="left").pack(anchor="w",padx=16)
        hp=app_homepage(app)
        if hp: tk.Button(win,text=f"🌐 Abrir web oficial",bg="#dbeafe",padx=10,pady=6,command=lambda: __import__("webbrowser").open(hp)).pack(anchor="w",padx=16,pady=8)
        # Botones instalar / desinstalar desde ficha
        brow=tk.Frame(win); brow.pack(fill="x",padx=16,pady=4)
        tk.Button(brow,text="🛒 Instalar",bg="#1a5fb4",fg="white",padx=12,pady=8,command=lambda: (win.destroy(), vars_dict[app["id"]].set(True), update_count(), do_install())).pack(side="left",padx=(0,6))
        tk.Button(brow,text="🗑️ Desinstalar",bg="#fee2e2",padx=12,pady=8,command=lambda: (win.destroy(), uninstall_single(app))).pack(side="left")
        # Info Flathub (capturas, web) solo para flatpak, en segundo plano
        if app["kind"]=="flatpak":
            info_label=tk.Label(win,text="Cargando info de Flathub (icono, capturas)...",fg="#64748b",wraplength=520,justify="left"); info_label.pack(anchor="w",padx=16,pady=8)
            def _load_info():
                info=get_flathub_info(spec.get("flatpak_id",""))
                def _show():
                    try:
                        if not info: info_label.config(text="Sin info extra de Flathub (sin internet o sin ficha)."); return
                        parts=[]
                        if info.get("name"): parts.append(f"Nombre en Flathub: {info['name']}")
                        if info.get("summary"): parts.append(f"Resumen: {info['summary']}")
                        if info.get("description"): parts.append(f"Descripción: {info['description'][:600]}")
                        if info.get("homepage"): parts.append(f"Web: {info['homepage']}")
                        if info.get("icon"): parts.append(f"Icono: {info['icon']}")
                        shots=info.get("screenshots") or []
                        if shots: parts.append(f"Capturas: {len(shots)} disponibles en Flathub")
                        info_label.config(text="\n\n".join(parts) if parts else "Sin info extra.")
                        if shots:
                            for i,s in enumerate(shots[:3]):
                                u=s.get("url") if isinstance(s,dict) else str(s)
                                tk.Button(win,text=f"🖼️ Ver captura {i+1}",bg="#fef3c7",padx=8,pady=4,command=lambda u=u: __import__("webbrowser").open(u)).pack(anchor="w",padx=16,pady=2)
                    except Exception: pass
                win.after(0,_show)
            threading.Thread(target=_load_info,daemon=True).start()
    def do_export_cesta():
        from tkinter import filedialog
        sel=[a["id"] for a in APPS if vars_dict[a["id"]].get()]
        if not sel: messagebox.showwarning("Cesta vacia","Marca apps para exportar."); return
        path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")],initialfile="mi-cesta.json",title="Exportar cesta")
        if not path: return
        data={"tipo":"lliurex-ninite-cesta","catalog_version":CATALOG_VERSION,"exported":__import__("datetime").date.today().isoformat(),"total":len(sel),"apps":sel}
        try:
            pathlib.Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8"); gui_log(f"Cesta exportada a {path} ({len(sel)} apps)"); messagebox.showinfo("Exportado",f"Cesta exportada: {len(sel)} apps\n{path}")
        except Exception as e: messagebox.showerror("Error",str(e))
    def do_import_cesta():
        from tkinter import filedialog
        path=filedialog.askopenfilename(filetypes=[("JSON","*.json"),("Todos","*.*")],title="Importar cesta")
        if not path: return
        try:
            data=json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
            ids=data.get("apps") if isinstance(data,dict) else data
            if isinstance(data,dict) and "id" in data: ids=[data["id"]]
            if not isinstance(ids,list): raise ValueError("Formato no reconocido")
            # soporta lista de ids o lista de apps
            norm=[]
            for x in ids:
                if isinstance(x,dict): norm.append(x.get("id"))
                else: norm.append(str(x))
            found=0
            for a in APPS:
                if a["id"] in norm: vars_dict[a["id"]].set(True); found+=1
            missing=[x for x in norm if x not in [a["id"] for a in APPS]]
            update_count(); apply_filter(); gui_log(f"Cesta importada de {path}: {found} apps marcadas. No encontradas: {missing}")
            messagebox.showinfo("Importado",f"Cesta importada: {found} apps marcadas.\nNo encontradas: {', '.join(missing) if missing else 'ninguna'}")
        except Exception as e: messagebox.showerror("Error importando",str(e))
    def do_install():
        sel=[a for a in APPS if vars_dict[a["id"]].get()]
        if not sel: messagebox.showwarning("Cesta vacia","Marca al menos una app."); return
        def worker():
            install_btn.config(state="disabled")
            for i,app in enumerate(sel):
                progress["value"]=0; progress_label.config(text=f"Instalando {app['name']}... ({i+1}/{len(sel)})")
                if app["id"] in status_labels: status_labels[app["id"]].config(text="Instalando...",fg="#d97706")
                gui_log(f"\n=== {app['name']} ===")
                try: dispatch_install(app,on_progress=gui_progress,logfn=gui_log)
                except Exception as e: gui_log(f"ERROR en {app['name']}: {e}")
                if app["id"] in status_labels:
                    try: status_labels[app["id"]].config(text="✅ Ya instalado" if dispatch_check(app) else "Error",fg="#15803d" if dispatch_check(app) else "#dc2626")
                    except Exception: pass
            progress["value"]=100; progress_label.config(text="Listo! Busca las apps en el menu."); gui_log("\nTerminado."); install_btn.config(state="normal"); messagebox.showinfo("Listo","Instalacion terminada.")
        threading.Thread(target=worker,daemon=True).start()
    def open_folder():
        import subprocess as sp
        try: sp.Popen(["xdg-open",str(BASE)])
        except Exception: messagebox.showinfo("Carpeta",str(BASE))
    btn_row=tk.Frame(bottom); btn_row.pack(fill="x",pady=4)
    install_btn=tk.Button(btn_row,text="🛒  INSTALAR CESTA",bg="#1a5fb4",fg="white",font=("Ubuntu",12,"bold"),padx=16,pady=10,command=do_install); install_btn.pack(side="left",fill="x",expand=True,padx=(0,8))
    tk.Button(btn_row,text="🗑️ Desinstalar cesta",padx=8,pady=10,command=do_uninstall_selected,bg="#fee2e2").pack(side="left",padx=(0,4))
    tk.Button(btn_row,text="🔄 Actualizar todo",padx=8,pady=10,command=do_update_all,bg="#dcfce7").pack(side="left",padx=(0,4))
    tk.Button(btn_row,text="🔍 Comprobar actualizaciones",padx=8,pady=10,command=do_check_updates).pack(side="left",padx=(0,4))
    tk.Button(btn_row,text="📦 Actualizar catálogo",padx=8,pady=10,command=do_refresh_catalog,bg="#fef3c7").pack(side="left",padx=(0,4))
    tk.Button(btn_row,text="💾 Exportar cesta",padx=8,pady=10,command=do_export_cesta,bg="#fef9c3").pack(side="left",padx=(0,4))
    tk.Button(btn_row,text="📂 Importar cesta",padx=8,pady=10,command=do_import_cesta,bg="#fef9c3").pack(side="left",padx=(0,4))
    tk.Button(btn_row,text="Abrir carpeta",padx=10,pady=10,command=open_folder).pack(side="left")
    tk.Button(btn_row,text="Todo lo visible",command=lambda: [vars_dict[a["id"]].set(True) for a in APPS if a["id"] in card_frames and card_frames[a["id"]].winfo_ismapped()] or update_count(),padx=6).pack(side="left",padx=4)
    tk.Button(btn_row,text="Vaciar cesta",command=lambda: [v.set(False) for v in vars_dict.values()] or update_count()).pack(side="left")
    tk.Label(right,text="Sin sudo • Todo en tu carpeta o Flatpak --user • Fuentes oficiales",fg="#64748b",font=("Ubuntu",9),pady=4).pack()
    build_cards(); gui_log(f"{APP_NAME} v{VERSION} - {len(APPS)} apps"); gui_log(f"Carpeta: {BASE}"); gui_log("Tienda: usa categorias, buscador, destacados, favoritos, ficha y packs."); gui_log(f"Catalogo v{CATALOG_VERSION} ({CATALOG_SOURCE})"); update_count()
    def _auto_check_catalog():
        try:
            remote,url=fetch_remote_catalog()
            if remote and parse_version(str(remote.get("catalog_version",CATALOG_VERSION))) > parse_version(CATALOG_VERSION):
                def _show_banner():
                    try: catalog_label.config(text=f"⚠️ Hay catálogo nuevo v{remote.get('catalog_version')} • Pulsa 'Actualizar catálogo' • {url}",fg="#fde68a")
                    except Exception: pass
                    gui_log(f"⚠️ Hay catálogo nuevo v{remote.get('catalog_version')} en GitHub. Pulsa 'Actualizar catálogo'.")
                root.after(0,_show_banner)
        except Exception: pass
    threading.Thread(target=_auto_check_catalog,daemon=True).start()
    root.mainloop()
if __name__=="__main__":
    args=sys.argv[1:]
    # --proxy=... / --test-red / --sin-proxy
    for _a in list(args):
        if _a.startswith("--proxy="): CLI_PROXY=_a.split("=",1)[1].strip()
        if _a=="--sin-proxy": CLI_PROXY=""
    if "--test-red" in args:
        test_red(); sys.exit(0)
    if "--list" in args:
        print(f"Catalogo v{CATALOG_VERSION} ({CATALOG_SOURCE}) - {len(APPS)} apps")
        for a in APPS: print(f"{a['id']:14} [{a['category']}] {a['name']} - {a['desc']}")
    elif "--uninstall" in args:
        ids=[x for x in args if x not in ("--uninstall","--cli")]
        for app in APPS:
            if app["id"] in ids:
                print(f"Desinstalando {app['name']}...")
                try: dispatch_uninstall(app,logfn=print)
                except Exception as e: print(f"ERROR {e}")
    elif "--update-all" in args:
        print("Actualizando todo...")
        if shutil.which("flatpak"):
            try: run_cmd(["flatpak","update","--user","-y"],print)
            except Exception as e: print(f"ERROR flatpak: {e}")
        for app in APPS:
            if app["kind"]!="flatpak" and dispatch_check(app):
                print(f"Reinstalando {app['name']}...")
                try: dispatch_install(app,logfn=print)
                except Exception as e: print(f"ERROR {e}")
    elif "--check-updates" in args:
        print(f"Catalogo local v{CATALOG_VERSION} ({CATALOG_SOURCE})")
        remote,url=fetch_remote_catalog()
        if remote: print(f"Catalogo GitHub v{remote.get('catalog_version')} ({url})")
        else: print("Sin internet / no se pudo descargar catalogo")
        print(f"Instaladas: {sum(1 for a in APPS if dispatch_check(a))}/{len(APPS)}")
    elif "--cli" in args:
        if "--all" in args: sel=[a["id"] for a in APPS]
        else:
            print(f"Total {len(APPS)} apps. Numeros, 'todo', o categoria")
            for i,a in enumerate(APPS,1): print(f"  {i:3}. [{a['category']}] {a['name']}")
            ans=input("\n> ").strip(); low=ans.lower()
            if low in ("todo","all","todas",""): sel=[a["id"] for a in APPS]
            elif low.capitalize() in CATEGORIES: sel=[a["id"] for a in APPS if a["category"]==low.capitalize()]
            else:
                sel=[]
                for part in ans.replace(","," ").split():
                    try:
                        idx=int(part)-1
                        if 0<=idx<len(APPS): sel.append(APPS[idx]["id"])
                    except Exception: pass
        run_cli(sel)
    else:
        if not os.environ.get("DISPLAY") and sys.platform.startswith("linux"): run_cli([a["id"] for a in APPS])
        else: run_gui()
