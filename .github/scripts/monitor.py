"""Gera assets/monitor.svg: as estatísticas do perfil no estilo BryanOS/SysHub.

Uso: GH_TOKEN=... python monitor.py <usuario> <saida.svg>
Só usa a biblioteca padrão do Python.
"""
import json, os, sys, urllib.request
from datetime import date, datetime, timedelta, timezone

USER, OUT = sys.argv[1], sys.argv[2]
TOKEN = os.environ["GH_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100) {
      totalCount
      nodes { stargazerCount }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
    headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-monitor"},
)
data = json.load(urllib.request.urlopen(req))["data"]["user"]

cal = data["contributionsCollection"]["contributionCalendar"]
weeks = cal["weeks"]
days = [d for w in weeks for d in w["contributionDays"]]
total = cal["totalContributions"]
stars = sum(n["stargazerCount"] for n in data["repositories"]["nodes"])
repos = data["repositories"]["totalCount"]
followers = data["followers"]["totalCount"]

# sequências
longest = run = 0
for d in days:
    run = run + 1 if d["contributionCount"] > 0 else 0
    longest = max(longest, run)
current = 0
seq = days[:]
if seq and seq[-1]["contributionCount"] == 0:  # hoje ainda sem commit não quebra a sequência
    seq = seq[:-1]
for d in reversed(seq):
    if d["contributionCount"] == 0:
        break
    current += 1

weekday_names = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
by_wd = [0] * 7
for d in days:
    by_wd[date.fromisoformat(d["date"]).weekday()] += d["contributionCount"]
best_wd = weekday_names[by_wd.index(max(by_wd))] if any(by_wd) else "—"
best_day = max(days, key=lambda d: d["contributionCount"]) if days else {"contributionCount": 0}

now = datetime.now(timezone(timedelta(hours=-3)))

# ---------- SVG ----------
W, H = 1200, 425
SANS = "'Segoe UI','Inter',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Fira Code',Consolas,Menlo,monospace"

def widget(x, label, value, unit, color, delay):
    return f'''<g class="w" style="animation-delay:{delay}s" transform="translate({x} 64)">
      <rect width="262" height="118" rx="14" fill="#111933" stroke="#26305a"/>
      <rect x="0" y="18" width="3" height="30" rx="1.5" fill="{color}"/>
      <text x="18" y="32" font-family="{SANS}" font-size="12" font-weight="700" fill="#8a96c4" letter-spacing=".8">{label}</text>
      <text x="18" y="88" font-family="{SANS}" font-size="46" font-weight="800" fill="#ffffff">{value}</text>
      <text x="{18 + len(str(value)) * 27 + 8}" y="88" font-family="{SANS}" font-size="15" font-weight="700" fill="{color}">{unit}</text>
    </g>'''

widgets = "\n    ".join([
    widget(24,  "CONTRIBUIÇÕES · 12 MESES", total, "no ano", "#7c5cff", .1),
    widget(302, "SEQUÊNCIA ATUAL", current, "dias", "#2ee59d", .25),
    widget(580, "MAIOR SEQUÊNCIA", longest, "dias", "#febc2e", .4),
    widget(858, "REPOS PÚBLICOS", repos, f"· {followers} seguidores", "#5ce1e6", .55),
])

# equalizer: uma barra por semana
wk = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
mx = max(wk) or 1
n = len(wk)
gx, gy, gw, gh = 40, 230, 1120, 150
bw = gw / n
bars, labels = [], []
last_month = None
for i, (v, w) in enumerate(zip(wk, weeks)):
    h = max(3, v / mx * gh)
    x = gx + i * bw
    op = .35 + .65 * (v / mx)
    bars.append(f'<rect class="b" style="animation-delay:{.6 + i * .025:.3f}s" x="{x + 1.5:.1f}" y="{gy + gh - h:.1f}" width="{bw - 3:.1f}" height="{h:.1f}" rx="2" fill="url(#bar)" opacity="{op:.2f}"/>')
    m = date.fromisoformat(w["contributionDays"][0]["date"]).month
    if m != last_month:
        if last_month is not None:
            nome = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"][m - 1]
            labels.append(f'<text x="{x:.1f}" y="{gy + gh + 20}" font-family="{MONO}" font-size="11" fill="#5b6a99">{nome}</text>')
        last_month = m

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Monitor do sistema: {total} contribuições no último ano">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070a18"/><stop offset="1" stop-color="#120b2b"/></linearGradient>
    <linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#3b6cff"/><stop offset=".6" stop-color="#a24bff"/><stop offset="1" stop-color="#5ce1e6"/></linearGradient>
    <linearGradient id="sweep" x1="0" x2="1"><stop offset="0" stop-color="#5ce1e6" stop-opacity="0"/><stop offset=".5" stop-color="#5ce1e6" stop-opacity=".18"/><stop offset="1" stop-color="#5ce1e6" stop-opacity="0"/></linearGradient>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#8fa8ff" opacity=".1"/></pattern>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="45"/></filter>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
    <clipPath id="graph"><rect x="{gx}" y="{gy - 10}" width="{gw}" height="{gh + 10}"/></clipPath>
    <style>
      .w{{opacity:0;animation:in .7s ease-out forwards}}
      @keyframes in{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
      .b{{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:gr .8s cubic-bezier(.2,.8,.3,1.2) forwards}}
      @keyframes gr{{to{{transform:scaleY(1)}}}}
      .sw{{animation:sw 5s linear infinite}}
      @keyframes sw{{from{{transform:translateX(-160px)}}to{{transform:translateX({gw + 40}px)}}}}
      .pulse{{animation:pu 1.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
      @keyframes pu{{0%{{transform:scale(1);opacity:1}}70%{{transform:scale(2.6);opacity:0}}100%{{opacity:0}}}}
    </style>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <rect width="{W}" height="{H}" fill="url(#dots)"/>
    <g filter="url(#blur)"><circle cx="1000" cy="420" r="180" fill="#6a3dff" opacity=".28"/><circle cx="150" cy="60" r="140" fill="#3b6cff" opacity=".2"/></g>

    <rect width="{W}" height="40" fill="#121a35"/>
    <rect x="18" y="13" width="14" height="14" rx="4" fill="url(#bar)"/>
    <text x="42" y="25" font-family="{SANS}" font-size="13" font-weight="700" fill="#dfe6ff">Monitor do sistema · BryanOS</text>
    <circle class="pulse" cx="{W - 222}" cy="20" r="4" fill="#2ee59d"/><circle cx="{W - 222}" cy="20" r="4" fill="#2ee59d"/>
    <text x="{W - 24}" y="25" text-anchor="end" font-family="{MONO}" font-size="12" fill="#8fa3d9">ao vivo · {now:%d/%m/%Y}</text>

    {widgets}

    <text x="{gx}" y="{gy - 24}" font-family="{SANS}" font-size="12" font-weight="700" fill="#8a96c4" letter-spacing=".8">ATIVIDADE POR SEMANA</text>
    <text x="{gx + gw}" y="{gy - 24}" text-anchor="end" font-family="{MONO}" font-size="12" fill="#8fa3d9">dia mais produtivo: {best_wd} · recorde: {best_day["contributionCount"]} num dia</text>
    <g stroke="#26305a" stroke-dasharray="2 6"><line x1="{gx}" y1="{gy}" x2="{gx + gw}" y2="{gy}"/><line x1="{gx}" y1="{gy + gh / 2}" x2="{gx + gw}" y2="{gy + gh / 2}"/></g>
    <line x1="{gx}" y1="{gy + gh}" x2="{gx + gw}" y2="{gy + gh}" stroke="#26305a"/>
    {"".join(bars)}
    <g clip-path="url(#graph)"><rect class="sw" x="{gx}" y="{gy - 10}" width="120" height="{gh + 10}" fill="url(#sweep)"/></g>
    {"".join(labels)}

    <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="none" stroke="#7c5cff" stroke-opacity=".3"/>
  </g>
</svg>
'''
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w", encoding="utf-8").write(svg)
print(f"ok: {total} contribuições, sequência {current}/{longest}, {repos} repos, {followers} seguidores")
