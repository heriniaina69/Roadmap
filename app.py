import os, json, time, socket, platform, threading
from flask import Flask, jsonify, request

app = Flask(__name__)
DATA_FILE = os.environ.get("DATA_FILE", "/app/data/data.json")
START = time.time()
LOCK = threading.Lock()

ROADMAP = [
    {"id": "python", "titre": "1. Python : les bases", "icone": "🐍", "niveau": "Débutant", "lecons": [
        {"id": "py1", "titre": "Variables, listes, dictionnaires", "cmd": "python3 -c \"print({'a': 1, 'liste': [1, 2, 3]})\""},
        {"id": "py2", "titre": "Fonctions et modules", "cmd": "python3 -c \"import math; print(math.sqrt(16))\""},
        {"id": "py3", "titre": "Environnement virtuel et pip", "cmd": "python3 -m venv .venv && source .venv/bin/activate && pip install flask"},
    ]},
    {"id": "flask", "titre": "2. Flask : créer une API web", "icone": "🌶️", "niveau": "Débutant", "lecons": [
        {"id": "fl1", "titre": "Routes et réponses HTML", "cmd": "curl http://localhost:5000/"},
        {"id": "fl2", "titre": "API JSON (GET, POST, DELETE)", "cmd": "curl -X POST localhost:5000/api/taches -H 'Content-Type: application/json' -d '{\"titre\":\"Test\"}'"},
        {"id": "fl3", "titre": "Endpoint de santé (/health)", "cmd": "curl http://localhost:5000/health"},
    ]},
    {"id": "docker", "titre": "3. Docker : images et conteneurs", "icone": "🐳", "niveau": "Débutant", "lecons": [
        {"id": "dk1", "titre": "Image vs conteneur", "cmd": "sudo docker images && sudo docker ps -a"},
        {"id": "dk2", "titre": "Lancer, arrêter, supprimer", "cmd": "sudo docker run -d --name monapp -p 5000:5000 monapp:2.0"},
        {"id": "dk3", "titre": "Logs et shell dans le conteneur", "cmd": "sudo docker logs -f monapp"},
        {"id": "dk4", "titre": "Entrer dans le conteneur", "cmd": "sudo docker exec -it monapp bash"},
    ]},
    {"id": "dockerfile", "titre": "4. Dockerfile : construire son image", "icone": "📦", "niveau": "Intermédiaire", "lecons": [
        {"id": "df1", "titre": "FROM, WORKDIR, COPY, RUN, CMD", "cmd": "cat Dockerfile"},
        {"id": "df2", "titre": "Cache de build et .dockerignore", "cmd": "sudo docker build --load -t monapp:2.0 ."},
        {"id": "df3", "titre": "Tags et versions", "cmd": "sudo docker tag monapp:2.0 monapp:latest"},
    ]},
    {"id": "data", "titre": "5. Données : volumes et variables", "icone": "💾", "niveau": "Intermédiaire", "lecons": [
        {"id": "da1", "titre": "Volume pour garder les données", "cmd": "sudo docker run -d --name monapp -p 5000:5000 -v monapp-data:/app/data monapp:2.0"},
        {"id": "da2", "titre": "Variables d'environnement", "cmd": "sudo docker run -d -e APP_NAME='Mon Cours' -p 5000:5000 monapp:2.0"},
        {"id": "da3", "titre": "Inspecter un volume", "cmd": "sudo docker volume ls && sudo docker volume inspect monapp-data"},
    ]},
    {"id": "reseau", "titre": "6. Réseau et Docker Compose", "icone": "🔗", "niveau": "Intermédiaire", "lecons": [
        {"id": "rs1", "titre": "Ports et réseaux", "cmd": "sudo docker network ls"},
        {"id": "rs2", "titre": "Fichier docker-compose.yml", "cmd": "sudo docker compose up -d --build"},
        {"id": "rs3", "titre": "Plusieurs services (app + base)", "cmd": "sudo docker compose ps"},
    ]},
    {"id": "prod", "titre": "7. Vers la production", "icone": "🚀", "niveau": "Avancé", "lecons": [
        {"id": "pr1", "titre": "Gunicorn à la place du serveur de dev", "cmd": "pip install gunicorn && gunicorn -b 0.0.0.0:5000 app:app"},
        {"id": "pr2", "titre": "HEALTHCHECK et utilisateur non-root", "cmd": "sudo docker inspect --format='{{.State.Health.Status}}' monapp"},
        {"id": "pr3", "titre": "Publier sur Docker Hub", "cmd": "sudo docker login && sudo docker push utilisateur/monapp:2.0"},
    ]},
]
LECONS = {l["id"] for m in ROADMAP for l in m["lecons"]}


def load():
    try:
        with open(DATA_FILE) as f:
            d = json.load(f)
    except Exception:
        d = {}
    d.setdefault("done", [])
    d.setdefault("taches", [
        {"id": 1, "titre": "Apprendre Python", "fait": True},
        {"id": 2, "titre": "Apprendre Docker", "fait": False},
        {"id": 3, "titre": "Déployer mon application", "fait": False},
    ])
    return d


def save(d):
    try:
        os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
        with open(DATA_FILE, "w") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Sauvegarde impossible:", e)


def roadmap_state(d):
    done = set(d["done"])
    out, total, ok = [], 0, 0
    for m in ROADMAP:
        ls = [dict(l, fait=l["id"] in done) for l in m["lecons"]]
        n = sum(1 for l in ls if l["fait"])
        total += len(ls)
        ok += n
        out.append(dict(m, lecons=ls, fait=n, total=len(ls)))
    pct = round(100 * ok / total) if total else 0
    return {"modules": out, "fait": ok, "total": total, "pourcentage": pct}


@app.route("/health")
def health():
    return jsonify(status="ok", uptime=round(time.time() - START))


@app.route("/api/info")
def info():
    return jsonify(
        app=os.environ.get("APP_NAME", "Cours Python + Docker"),
        hostname=socket.gethostname(),
        python=platform.python_version(),
        systeme=platform.platform(),
        pid=os.getpid(),
        dans_docker=os.path.exists("/.dockerenv"),
        uptime=round(time.time() - START),
        donnees=DATA_FILE,
    )


@app.route("/api/roadmap")
def roadmap():
    with LOCK:
        return jsonify(roadmap_state(load()))


@app.route("/api/lecons/<lid>/toggle", methods=["POST"])
def toggle_lecon(lid):
    if lid not in LECONS:
        return jsonify(erreur="leçon inconnue"), 404
    with LOCK:
        d = load()
        if lid in d["done"]:
            d["done"].remove(lid)
        else:
            d["done"].append(lid)
        save(d)
        return jsonify(roadmap_state(d))


@app.route("/api/reset", methods=["POST"])
def reset():
    with LOCK:
        d = load()
        d["done"] = []
        save(d)
    return jsonify(ok=True)


@app.route("/api/taches", methods=["GET", "POST"])
def taches():
    with LOCK:
        d = load()
        if request.method == "POST":
            titre = ((request.get_json(silent=True) or {}).get("titre") or "").strip()
            if not titre:
                return jsonify(erreur="titre requis"), 400
            nid = max([t["id"] for t in d["taches"]] + [0]) + 1
            d["taches"].append({"id": nid, "titre": titre[:120], "fait": False})
            save(d)
        return jsonify(d["taches"])


@app.route("/api/taches/<int:tid>", methods=["PATCH", "DELETE"])
def tache(tid):
    with LOCK:
        d = load()
        t = next((t for t in d["taches"] if t["id"] == tid), None)
        if not t:
            return jsonify(erreur="introuvable"), 404
        if request.method == "DELETE":
            d["taches"].remove(t)
        else:
            t["fait"] = not t["fait"]
        save(d)
        return jsonify(d["taches"])


PAGE = r"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cours Python + Docker</title>
<style>
:root{--bg:#f4f6fb;--card:#fff;--txt:#1b2033;--mut:#667;--bd:#e3e7f1;--pri:#4f46e5;--pri2:#7c3aed;--ok:#16a34a;--code:#0f172a;--codet:#a5f3fc}
[data-theme=dark]{--bg:#0d1117;--card:#161b26;--txt:#e6e9f2;--mut:#8b93a7;--bd:#262d3d;--code:#05080f}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--txt);line-height:1.5}
header{background:linear-gradient(135deg,var(--pri),var(--pri2));color:#fff;padding:28px 20px 70px}
.wrap{max-width:1000px;margin:0 auto;padding:0 16px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
h1{margin:0;font-size:1.7rem}
.sub{opacity:.85;margin:4px 0 0}
button{font:inherit;cursor:pointer;border:0;border-radius:10px;padding:8px 14px}
.ghost{background:rgba(255,255,255,.2);color:#fff}
.ghost:hover{background:rgba(255,255,255,.3)}
main{margin-top:-48px;padding-bottom:40px}
.card{background:var(--card);border:1px solid var(--bd);border-radius:16px;padding:20px;margin-bottom:18px;box-shadow:0 6px 20px rgba(20,30,70,.06)}
.card h2{margin:0 0 14px;font-size:1.15rem}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.stat{background:var(--bg);border-radius:12px;padding:12px 14px}
.stat b{display:block;font-size:1.3rem}
.stat span{color:var(--mut);font-size:.85rem}
.bar{height:12px;background:var(--bg);border-radius:99px;overflow:hidden;margin:12px 0 4px}
.bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--pri),var(--pri2));transition:width .5s}
details{border:1px solid var(--bd);border-radius:12px;margin-bottom:10px;background:var(--card)}
summary{cursor:pointer;padding:12px 14px;display:flex;justify-content:space-between;align-items:center;gap:10px;font-weight:600;list-style:none}
summary::-webkit-details-marker{display:none}
.badge{font-size:.72rem;font-weight:600;padding:2px 9px;border-radius:99px;background:var(--bg);color:var(--mut);white-space:nowrap}
.badge.ok{background:#dcfce7;color:#166534}
.lecon{padding:10px 14px;border-top:1px solid var(--bd)}
.lecon label{display:flex;gap:10px;align-items:center;cursor:pointer}
.lecon input{width:18px;height:18px;accent-color:var(--pri)}
.lecon.fait label span{text-decoration:line-through;color:var(--mut)}
pre{position:relative;margin:8px 0 0;background:var(--code);color:var(--codet);padding:10px 70px 10px 12px;border-radius:10px;overflow-x:auto;font-size:.82rem}
pre button{position:absolute;right:6px;top:6px;padding:3px 9px;font-size:.75rem;background:#334155;color:#fff}
form{display:flex;gap:8px;margin-bottom:12px}
input[type=text]{flex:1;padding:10px 12px;border-radius:10px;border:1px solid var(--bd);background:var(--bg);color:var(--txt);font:inherit}
.pri{background:var(--pri);color:#fff}
.pri:hover{background:var(--pri2)}
.tache{display:flex;align-items:center;gap:10px;padding:9px 4px;border-bottom:1px solid var(--bd)}
.tache.fait span{text-decoration:line-through;color:var(--mut)}
.tache span{flex:1}
.del{background:transparent;color:#dc2626;padding:4px 8px}
.api a{display:inline-block;margin:3px 6px 3px 0;padding:5px 11px;border-radius:99px;background:var(--bg);color:var(--pri);text-decoration:none;font-size:.85rem;border:1px solid var(--bd)}
footer{text-align:center;color:var(--mut);font-size:.85rem;padding-bottom:30px}
</style>
</head>
<body>
<header><div class="wrap">
  <div class="top">
    <div><h1>🐳 Cours Python + Docker</h1><p class="sub">Roadmap interactive : de zéro à la mise en production</p></div>
    <div><button class="ghost" id="theme">🌓 Thème</button> <button class="ghost" id="reset">↺ Réinitialiser</button></div>
  </div>
</div></header>
<main class="wrap">
  <section class="card">
    <h2>📊 Ma progression</h2>
    <div class="bar"><i id="bar"></i></div>
    <div id="pct" style="color:var(--mut);font-size:.9rem"></div>
    <div class="stats" id="stats" style="margin-top:12px"></div>
  </section>
  <section class="card"><h2>🗺️ Roadmap d'apprentissage</h2><div id="roadmap"></div></section>
  <section class="card"><h2>✅ Mes tâches</h2>
    <form id="form"><input type="text" id="titre" placeholder="Nouvelle tâche..." maxlength="120" required><button class="pri">Ajouter</button></form>
    <div id="taches"></div>
  </section>
  <section class="card api"><h2>🔌 Endpoints de l'API</h2>
    <a href="/api/roadmap" target="_blank">/api/roadmap</a>
    <a href="/api/taches" target="_blank">/api/taches</a>
    <a href="/api/info" target="_blank">/api/info</a>
    <a href="/health" target="_blank">/health</a>
  </section>
</main>
<footer>Flask + Docker · projet éducatif</footer>
<script>
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(u,m='GET',b){const r=await fetch(u,{method:m,headers:{'Content-Type':'application/json'},body:b?JSON.stringify(b):undefined});return r.json();}
const fmt=s=>s<60?s+' s':s<3600?Math.floor(s/60)+' min':Math.floor(s/3600)+' h '+Math.floor(s%60)+' min';
const openMods=new Set();

function drawRoadmap(r){
  $('#bar').style.width=r.pourcentage+'%';
  $('#pct').textContent=r.pourcentage+'% terminé ('+r.fait+' / '+r.total+' leçons)';
  $('#roadmap').innerHTML=r.modules.map(m=>`
    <details data-id="${m.id}" ${openMods.has(m.id)?'open':''}>
      <summary><span>${m.icone} ${esc(m.titre)}</span>
        <span><span class="badge">${m.niveau}</span> <span class="badge ${m.fait===m.total?'ok':''}">${m.fait}/${m.total}</span></span></summary>
      ${m.lecons.map(l=>`
        <div class="lecon ${l.fait?'fait':''}">
          <label><input type="checkbox" data-id="${l.id}" ${l.fait?'checked':''}><span>${esc(l.titre)}</span></label>
          <pre><code>${esc(l.cmd)}</code><button data-cmd="${esc(l.cmd)}">Copier</button></pre>
        </div>`).join('')}
    </details>`).join('');
  document.querySelectorAll('details').forEach(d=>d.addEventListener('toggle',()=>{d.open?openMods.add(d.dataset.id):openMods.delete(d.dataset.id)}));
  document.querySelectorAll('.lecon input').forEach(c=>c.addEventListener('change',async()=>drawRoadmap(await api('/api/lecons/'+c.dataset.id+'/toggle','POST'))));
  document.querySelectorAll('pre button').forEach(b=>b.addEventListener('click',()=>{navigator.clipboard.writeText(b.dataset.cmd);b.textContent='Copié ✓';setTimeout(()=>b.textContent='Copier',1200)}));
}
function drawTaches(t){
  $('#taches').innerHTML=t.length?t.map(x=>`
    <div class="tache ${x.fait?'fait':''}">
      <input type="checkbox" data-id="${x.id}" ${x.fait?'checked':''}>
      <span>${esc(x.titre)}</span>
      <button class="del" data-del="${x.id}">✕</button>
    </div>`).join(''):'<p style="color:var(--mut)">Aucune tâche.</p>';
  document.querySelectorAll('.tache input').forEach(c=>c.addEventListener('change',async()=>drawTaches(await api('/api/taches/'+c.dataset.id,'PATCH'))));
  document.querySelectorAll('[data-del]').forEach(b=>b.addEventListener('click',async()=>drawTaches(await api('/api/taches/'+b.dataset.del,'DELETE'))));
}
async function drawInfo(){
  const i=await api('/api/info');
  $('#stats').innerHTML=[
    ['Hôte',i.hostname],['Python',i.python],['Dans Docker',i.dans_docker?'Oui ✅':'Non'],['Uptime',fmt(i.uptime)],['PID',i.pid]
  ].map(([k,v])=>`<div class="stat"><b>${esc(v)}</b><span>${k}</span></div>`).join('');
}
$('#form').addEventListener('submit',async e=>{e.preventDefault();const v=$('#titre').value.trim();if(!v)return;drawTaches(await api('/api/taches','POST',{titre:v}));$('#titre').value='';});
$('#reset').addEventListener('click',async()=>{if(confirm('Réinitialiser la progression ?')){await api('/api/reset','POST');drawRoadmap(await api('/api/roadmap'));}});
$('#theme').addEventListener('click',()=>{const d=document.documentElement;const n=d.dataset.theme==='dark'?'light':'dark';d.dataset.theme=n;localStorage.setItem('theme',n);});
document.documentElement.dataset.theme=localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
(async()=>{drawRoadmap(await api('/api/roadmap'));drawTaches(await api('/api/taches'));drawInfo();setInterval(drawInfo,5000);})();
</script>
</body>
</html>"""


@app.route("/")
def accueil():
    return PAGE


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
