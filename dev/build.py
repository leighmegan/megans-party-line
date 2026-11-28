"""Build the site: check every card, stamp the build, write dist/site, and copy site + sources into the GitHub checkout.
   python3 build.py            build only
   python3 build.py --repo DIR  also copy into a clone of leighmegan/megans-party-line (site at the top, sources in dev/)"""
import json, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
subprocess.run([sys.executable, "build_cards.py", "--write", "--quiet"], check=True)
stamp = time.strftime("%Y%m%d-%H%M")
def stamped(name): return open(os.path.join("src", name), encoding="utf-8").read().replace("__BUILD__", stamp)
# ?v= on the manifest and icons makes Safari fetch fresh copies; it keeps old ones for a long time otherwise
pwa = (f'<link rel="manifest" href="manifest.webmanifest?v={stamp}"><link rel="apple-touch-icon" sizes="180x180" href="pl-icon-180.png?v={stamp}"><link rel="icon" type="image/png" sizes="192x192" href="pl-icon-192.png?v={stamp}">'
       '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Party Line">')
sw_reg = "try{if('serviceWorker' in navigator&&location.protocol==='https:'&&window.top===window)navigator.serviceWorker.register('sw.js')}catch(e){}"
FONTS = sorted(f for f in os.listdir("src/fonts") if f.endswith(".woff2"))
cache = ["./", "./index.html", "./styles.css", "./app.js", "./cards.json", "./manifest.webmanifest", "./pl-icon-192.png", "./pl-icon-512.png", "./pl-icon-maskable.png", "./pl-icon-180.png"] + ["./fonts/" + f for f in FONTS]
sw = f"""const C='mt-{stamp}';
self.addEventListener('install',e=>{{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>c.addAll({json.dumps(cache)})))}});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
 e.respondWith(fetch(e.request).then(r=>{{const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp));return r}}).catch(()=>caches.match(e.request,{{ignoreSearch:true}}).then(r=>r||caches.match('./index.html'))))}});
"""
manifest = json.dumps({"name": "Party Line", "short_name": "Party Line", "start_url": "./", "scope": "./", "display": "standalone",
    "background_color": "#0D1226", "theme_color": "#0D1226",
    "icons": [{"src": f"pl-icon-192.png?v={stamp}", "sizes": "192x192", "type": "image/png"}, {"src": f"pl-icon-512.png?v={stamp}", "sizes": "512x512", "type": "image/png", "purpose": "any"}, {"src": f"pl-icon-maskable.png?v={stamp}", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}, indent=1)
site = "dist/site"; os.makedirs(site, exist_ok=True)
for name, text in {"index.html": stamped("index.html").replace("<!--PWA-->", pwa), "styles.css": stamped("styles.css"),
                   "app.js": stamped("app.js").replace("/*SW*/", sw_reg), "sw.js": sw, "manifest.webmanifest": manifest}.items():
    open(os.path.join(site, name), "w", encoding="utf-8").write(text)
shutil.copy("cards.json", site)
shutil.rmtree(os.path.join(site, "fonts"), ignore_errors=True); os.makedirs(os.path.join(site, "fonts"))
for f in FONTS: shutil.copy(os.path.join("src/fonts", f), os.path.join(site, "fonts"))
for icon in ("pl-icon-192.png", "pl-icon-512.png", "pl-icon-maskable.png", "pl-icon-180.png"):
    if os.path.exists(os.path.join("src", icon)): shutil.copy(os.path.join("src", icon), site)
if "--repo" in sys.argv:
    repo = sys.argv[sys.argv.index("--repo") + 1]
    for f in os.listdir(site):
        if os.path.isfile(os.path.join(site, f)): shutil.copy(os.path.join(site, f), repo)
    shutil.rmtree(os.path.join(repo, "fonts"), ignore_errors=True); os.makedirs(os.path.join(repo, "fonts"))
    for f in FONTS: shutil.copy(os.path.join(site, "fonts", f), os.path.join(repo, "fonts"))
    dev = os.path.join(repo, "dev"); shutil.rmtree(dev, ignore_errors=True); os.makedirs(dev)
    for d in ("src", "cards", "tests"): shutil.copytree(d, os.path.join(dev, d), ignore=shutil.ignore_patterns("__pycache__"))
    for f in ("build.py", "build_cards.py", "ids.json"): shutil.copy(f, dev)
    open(os.path.join(repo, ".nojekyll"), "w").close()
print("build", stamp, "ok")
