#!/usr/bin/env python3
"""Génère le site final à partir de src/master.html (une vraie page HTML par URL).

Usage :  python3 build_pages.py
Sorties : index.html (accueil) + un dossier par page (services/, contact/, …),
          sitemap.xml, robots.txt et .cpanel.yml.
Seuls ces fichiers générés sont déployés ; src/ et ce script restent dans le dépôt.
"""
import json, os, re, datetime, html

ROOT = os.path.dirname(os.path.abspath(__file__))
ORIGIN = 'https://blar-immo.fr'
master = open(os.path.join(ROOT, 'src', 'master.html'), encoding='utf-8').read()
routes = json.load(open(os.path.join(ROOT, 'src', 'routes.json'), encoding='utf-8'))
today = datetime.date.today().isoformat()

# --- découpe des pages dans <main>
marker = re.compile(r'<div class="page(?: active)?" id="page-(\w+)">')
main_start = master.index('<main id="main"')
main_end = master.index('</main>')
marks = [(m.start(), m.group(1)) for m in marker.finditer(master, main_start, main_end)]
assert [k for _, k in marks] == list(routes.keys()) or set(k for _, k in marks) == set(routes.keys()), [k for _, k in marks]
blocks = {}
for i, (pos, key) in enumerate(marks):
    end = marks[i + 1][0] if i + 1 < len(marks) else main_end
    block = master[pos:end]
    block = re.sub(r'\s*<!--[^>]*-->\s*$', '\n', block)      # retire le commentaire « <!-- PAGE … --> » de fin
    block = block.replace('<div class="page active" id="page-%s">' % key, '<div class="page" id="page-%s">' % key, 1)
    blocks[key] = block
prefix = master[:marks[0][0]]
suffix = master[main_end:]

def esc(t):
    return html.escape(t, quote=True)

def render(key):
    r = routes[key]
    page = blocks[key].replace('<div class="page" id="page-%s">' % key, '<div class="page active" id="page-%s">' % key, 1)
    out = prefix + page + '\n' + suffix
    out = re.sub(r'<title>.*?</title>', lambda m: '<title>%s</title>' % esc(r['title']), out, count=1, flags=re.S)
    out = re.sub(r'(<meta name="description" id="meta-desc" content=")[^"]*(")', lambda m: m.group(1) + esc(r['desc']) + m.group(2), out, count=1)
    out = re.sub(r'(<link rel="canonical" id="meta-canonical" href=")[^"]*(")', lambda m: m.group(1) + ORIGIN + r['path'] + m.group(2), out, count=1)
    out = re.sub(r'(<meta property="og:title" id="og-title" content=")[^"]*(")', lambda m: m.group(1) + esc(r['title']) + m.group(2), out, count=1)
    out = re.sub(r'(<meta property="og:description" id="og-desc" content=")[^"]*(")', lambda m: m.group(1) + esc(r['desc']) + m.group(2), out, count=1)
    out = re.sub(r'(<meta property="og:url" id="og-url" content=")[^"]*(")', lambda m: m.group(1) + ORIGIN + r['path'] + m.group(2), out, count=1)
    # lien de navigation de la page courante
    return out

dirs = []
for key, r in routes.items():
    out = render(key)
    if r['path'] == '/':
        target = os.path.join(ROOT, 'index.html')
    else:
        d = os.path.join(ROOT, r['path'].strip('/'))
        os.makedirs(d, exist_ok=True)
        target = os.path.join(d, 'index.html')
        dirs.append(r['path'].strip('/'))
    open(target, 'w', encoding='utf-8').write(out)
    print('écrit', os.path.relpath(target, ROOT), len(out))

# --- sitemap.xml
urls = ''.join('  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n' % (ORIGIN, r['path'], today) for r in routes.values())
open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')

# --- robots.txt
open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8').write('User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n' % ORIGIN)

# --- déploiement cPanel : copie tout ce qui est publié
open(os.path.join(ROOT, '.cpanel.yml'), 'w', encoding='utf-8').write(
    '---\ndeployment:\n  tasks:\n    - export DEPLOYPATH=/home/yoge6637/public_html/\n'
    '    - /bin/cp index.html robots.txt sitemap.xml $DEPLOYPATH\n'
    '    - /bin/cp -R assets fonts %s $DEPLOYPATH\n' % ' '.join(dirs))
print('OK —', len(routes), 'pages')
