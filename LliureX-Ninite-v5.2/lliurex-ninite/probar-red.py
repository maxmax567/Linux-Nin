#!/usr/bin/env python3
# Probar si el firewall bloquea las descargas de LliureX Ninite
# Uso: python3 probar-red.py [--proxy http://IP:8080]
import sys, urllib.request, json
HEADERS={"User-Agent":"LliureX-Ninite/5.2 (test-red)"}
proxy=""
for a in sys.argv[1:]:
    if a.startswith("--proxy="): proxy=a.split("=",1)[1]
    if a.startswith("http"): proxy=a
def opener():
    if not proxy or proxy.startswith("socks"): return urllib.request.build_opener()
    return urllib.request.build_opener(urllib.request.ProxyHandler({"http":proxy,"https":proxy}))
urls=[("Flathub","https://dl.flathub.org/repo/flathub.flatpakrepo"),("Flathub API Sober","https://flathub.org/api/v2/appstream/org.vinegarhq.Sober"),("GitHub catalogo","https://raw.githubusercontent.com/maxmax567/Linux-Nin/main/Apps.json"),("GitHub","https://github.com"),("Ollama","https://ollama.com/download/ollama-linux-amd64.tgz"),("LM Studio","https://lmstudio.ai/download/latest/linux/x64"),("Roblox web (para comparar)","https://www.roblox.com")]
print(f"Proxy: {proxy or 'IP directa'}")
ok=0
for nombre,url in urls:
    try:
        req=urllib.request.Request(url,headers=HEADERS,method="HEAD")
        with opener().open(req,timeout=15) as r:
            print(f"  ✅ {nombre}: OK {r.status}"); ok+=1
    except Exception:
        try:
            req=urllib.request.Request(url,headers=HEADERS)
            with opener().open(req,timeout=15) as r:
                r.read(512); print(f"  ✅ {nombre}: OK {r.status} (GET)"); ok+=1
        except Exception as e:
            print(f"  ❌ {nombre}: BLOQUEADO - {str(e)[:160]}")
print(f"\n{ok}/{len(urls)} accesibles")
if ok>=6: print("→ La app debería descargar bien aunque la web de Roblox esté bloqueada.")
else: print("→ Prueba con proxy/VPN o compartir móvil y vuelve a correr este script con --proxy")
