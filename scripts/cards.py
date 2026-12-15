# Genera assets/streak.svg y assets/stats.svg con la API GraphQL de GitHub.
# Corre en GitHub Actions (GITHUB_TOKEN); sin servicios externos que se caigan o limiten.
# Solo librería estándar. Prueba local sin red: MOCK=1 python3 scripts/cards.py
import json, os, random, urllib.request
from datetime import date, datetime, timedelta, timezone

USER = os.environ.get('GH_USER', 'Duvancho321')
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets')
BG, FG, MUTED, LINE = '#0B1020', '#E6EAF5', '#8A93AD', '#1E2741'
BLUE, CYAN, GREEN, AMBER = '#1F4FD8', '#22D3EE', '#14CD43', '#F5A524'
FONT = "font-family='Segoe UI, Ubuntu, Helvetica, Arial, sans-serif'"


def gql(query, **variables):
    req = urllib.request.Request('https://api.github.com/graphql',
                                 json.dumps({'query': query, 'variables': variables}).encode(),
                                 {'Authorization': 'bearer ' + os.environ['GITHUB_TOKEN']})
    data = json.load(urllib.request.urlopen(req))
    if 'errors' in data: raise SystemExit(data['errors'])
    return data['data']


if os.environ.get('MOCK'):
    random.seed(3)
    today = date.today()
    created = date(2018, 9, 1)
    days = {created + timedelta(d): (random.random() < .45) * random.randint(1, 12)
            for d in range((today - created).days + 1)}
    for d in range(9): days[today - timedelta(d)] = d + 1
    year = dict(commits=412, prs=37, issues=21, private=180)
    repos = [dict(stars=s, langs=l) for s, l in [(3, {'Jupyter Notebook': (9e5, '#DA5B0B'), 'Python': (3e5, '#3572A5')}),
                                               (2, {'R': (4e5, '#198CE7'), 'HTML': (2e5, '#e34c26')}),
                                               (1, {'Python': (2e5, '#3572A5'), 'CSS': (5e4, '#563d7c')})]]
else:
    u = gql('query($l:String!){user(login:$l){createdAt}}', l=USER)['user']
    created = datetime.fromisoformat(u['createdAt'].replace('Z', '+00:00')).date()
    today = datetime.now(timezone.utc).date()
    days, start = {}, created
    while start <= today:                         # contributionsCollection abarca máximo un año
        end = min(start + timedelta(364), today)
        c = gql('''query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t){
                   contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}''',
                l=USER, f=start.isoformat() + 'T00:00:00Z', t=end.isoformat() + 'T23:59:59Z')
        for w in c['user']['contributionsCollection']['contributionCalendar']['weeks']:
            for d in w['contributionDays']:
                days[date.fromisoformat(d['date'])] = d['contributionCount']
        start = end + timedelta(1)
    y = gql('''query($l:String!){user(login:$l){contributionsCollection{totalCommitContributions
               totalPullRequestContributions totalIssueContributions restrictedContributionsCount}
               repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){nodes{stargazerCount
               languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}''', l=USER)['user']
    cc = y['contributionsCollection']
    year = dict(commits=cc['totalCommitContributions'], prs=cc['totalPullRequestContributions'],
                issues=cc['totalIssueContributions'], private=cc['restrictedContributionsCount'])
    repos = [dict(stars=n['stargazerCount'],
                  langs={e['node']['name']: (e['size'], e['node']['color'] or MUTED) for e in n['languages']['edges']})
             for n in y['repositories']['nodes']]

# Rachas: la actual no se rompe si hoy todavía no hay contribuciones
total = sum(days.values())
longest = run = 0
long_end = long_start = run_start = None
for d in sorted(days):
    if days[d]:
        run_start = run_start if run else d
        run += 1
        if run > longest: longest, long_start, long_end = run, run_start, d
    else:
        run = 0
cur, d = 0, today if days.get(today) else today - timedelta(1)
while days.get(d): cur, d = cur + 1, d - timedelta(1)
cur_start = d + timedelta(1)
MES = 'ene feb mar abr may jun jul ago sep oct nov dic'.split()
fd = lambda d: f'{d.day} {MES[d.month - 1]} {d.year}'
fmt = lambda a, b: f'{fd(a)} – {fd(b)}' if a and b else '—'

# Último año como mini-calendario
grid = ''
first = today - timedelta((today.weekday() + 1) % 7 + 52 * 7)
peak = max([days.get(first + timedelta(i), 0) for i in range(53 * 7)] + [1])
for i in range((today - first).days + 1):
    d = first + timedelta(i)
    v = days.get(d, 0)
    op = 0.12 if not v else 0.35 + 0.65 * min(1, v / peak)
    col = LINE if not v else GREEN
    grid += f"<rect x='{39 + (i // 7) * 14}' y='{146 + (i % 7) * 14}' width='11' height='11' rx='2' fill='{col}' opacity='{op:.2f}'/>"

H = 284
streak = f"""<svg xmlns='http://www.w3.org/2000/svg' width='820' height='{H}' viewBox='0 0 820 {H}' {FONT}>
<defs><linearGradient id='g' x1='0' x2='1'><stop offset='0' stop-color='{BLUE}'/><stop offset='.55' stop-color='{CYAN}'/><stop offset='1' stop-color='{GREEN}'/></linearGradient></defs>
<clipPath id='k'><rect width='820' height='{H}' rx='14'/></clipPath><g clip-path='url(#k)'><rect width='820' height='{H}' fill='{BG}'/><rect width='820' height='3' fill='url(#g)'/></g>
<g text-anchor='middle'>
<text x='137' y='62' font-size='34' font-weight='700' fill='{FG}'>{total:,}</text>
<text x='137' y='90' font-size='14' fill='{MUTED}'>Contribuciones totales</text>
<text x='137' y='112' font-size='11' fill='{MUTED}'>{MES[created.month - 1]} {created.year} – hoy</text>
<text x='410' y='62' font-size='34' font-weight='700' fill='{AMBER}'>{cur}</text>
<text x='410' y='90' font-size='14' fill='{FG}'>Racha actual (días)</text>
<text x='410' y='112' font-size='11' fill='{MUTED}'>{fmt(cur_start, cur_start + timedelta(cur - 1)) if cur else 'sin racha activa'}</text>
<text x='683' y='62' font-size='34' font-weight='700' fill='{CYAN}'>{longest}</text>
<text x='683' y='90' font-size='14' fill='{MUTED}'>Racha más larga (días)</text>
<text x='683' y='112' font-size='11' fill='{MUTED}'>{fmt(long_start, long_end)}</text>
</g>
<line x1='273' y1='36' x2='273' y2='116' stroke='{LINE}'/><line x1='546' y1='36' x2='546' y2='116' stroke='{LINE}'/>
{grid}
<text x='39' y='264' font-size='11' fill='{MUTED}'>Último año</text>
<text x='781' y='264' font-size='11' fill='{MUTED}' text-anchor='end'>Actualizado {fd(today)}</text>
</svg>"""

# Lenguajes (repos públicos propios, por tamaño de código). HTML se excluye: son salidas
# generadas (RMarkdown, presentaciones), no código escrito a mano.
SKIP = {'HTML'}
langs = {}
for r in repos:
    for n, (sz, c) in r['langs'].items():
        if n in SKIP: continue
        langs[n] = (langs.get(n, (0, c))[0] + sz, c)
top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:6]
tot = sum(v[0] for _, v in top) or 1
bar, legend, x = '', '', 30.0
for i, (n, (sz, c)) in enumerate(top):
    w = 760 * sz / tot
    bar += f"<rect x='{x:.1f}' y='176' width='{w:.1f}' height='10' fill='{c}'/>"
    x += w
    lx, ly = 30 + (i % 3) * 260, 210 + (i // 3) * 24
    legend += (f"<circle cx='{lx + 5}' cy='{ly - 4}' r='5' fill='{c}'/>"
               f"<text x='{lx + 16}' y='{ly}' font-size='13' fill='{FG}'>{n} <tspan fill='{MUTED}'>{100 * sz / tot:.1f}%</tspan></text>")
items = [('Commits (último año)', year['commits']), ('Pull requests', year['prs']), ('Issues', year['issues']),
         ('Contribuciones privadas', year['private']), ('Estrellas recibidas', sum(r['stars'] for r in repos)),
         ('Repos públicos', len(repos))]
nums = ''.join(f"<text x='{30 + (i % 3) * 260}' y='{58 + (i // 3) * 52}' font-size='13' fill='{MUTED}'>{k}</text>"
               f"<text x='{30 + (i % 3) * 260}' y='{80 + (i // 3) * 52}' font-size='22' font-weight='700' fill='{FG}'>{v:,}</text>"
               for i, (k, v) in enumerate(items))
H = 258
stats = f"""<svg xmlns='http://www.w3.org/2000/svg' width='820' height='{H}' viewBox='0 0 820 {H}' {FONT}>
<defs><linearGradient id='g' x1='0' x2='1'><stop offset='0' stop-color='{BLUE}'/><stop offset='.55' stop-color='{CYAN}'/><stop offset='1' stop-color='{GREEN}'/></linearGradient>
<clipPath id='c'><rect x='30' y='176' width='760' height='10' rx='5'/></clipPath></defs>
<clipPath id='k'><rect width='820' height='{H}' rx='14'/></clipPath><g clip-path='url(#k)'><rect width='820' height='{H}' fill='{BG}'/><rect width='820' height='3' fill='url(#g)'/></g>
<text x='30' y='26' font-size='12' fill='{MUTED}' letter-spacing='2'>ACTIVIDAD EN GITHUB</text>
{nums}
<text x='30' y='164' font-size='12' fill='{MUTED}' letter-spacing='2'>LENGUAJES MÁS USADOS</text>
<g clip-path='url(#c)'>{bar}</g>
{legend}
</svg>"""

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'streak.svg'), 'w').write(streak)
open(os.path.join(OUT, 'stats.svg'), 'w').write(stats)
print(f'total={total} actual={cur} larga={longest} lenguajes={[n for n, _ in top]}')
