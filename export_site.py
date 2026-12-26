import json
from pathlib import Path
import main

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / 'docs'
DOCS.mkdir(parents=True, exist_ok=True)

# Redirige l'archive des coupons vers docs/ pour la conserver entre deux runs GitHub Actions
main.COUPON_FILE = DOCS / 'coupons_v4.json'


def build_data():
    ms, date = main.cibles()
    ligues_needed = set(main.LIGUES) | {m['div'] for m in ms}
    hist_ligues = {dv: main.lire_ligue(dv) for dv in ligues_needed}
    mods = {dv: main.modele(rs) for dv, rs in hist_ligues.items()}

    matches = []
    data_for_coupons = []
    for m in ms:
        mod = mods.get(m['div'])
        if not mod:
            continue
        ratio = main.ratio_mt(hist_ligues[m['div']], m['dom'], m['ext'])
        poisson = main.calcul(mod, m['dom'], m['ext'], False, ratio)
        dc = main.calcul(mod, m['dom'], m['ext'], True, ratio)
        data_for_coupons.append((m, poisson, dc))
        matches.append({
            'div': m['div'],
            'pays': m['pays'],
            'ligue': m['ligue'],
            'date': m['d'].isoformat(),
            'heure': m['h'],
            'dom': m['dom'],
            'ext': m['ext'],
            'poisson': poisson,
            'dixon_coles': dc,
        })

    tickets = main.generer_coupons(data_for_coupons, date)
    archive = main.sauver_coupons(tickets, date)
    tickets = archive.get(date, tickets)

    payload = {
        'date': date,
        'summary': {
            'fixtures': len(ms),
            'analyzed': len(matches),
            'without_model': len(ms) - len(matches),
            'coupons': len(tickets),
            'selected_matches': sum(len(t) for t in tickets),
        },
        'matches': matches,
        'coupons': tickets,
        'links': main.DEFAULT_LINKS,
    }
    (DOCS / 'data.json').write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding='utf-8',
    )


def build_html():
    html_doc = main.page_html()
    marker = '<section id="admin"'
    if marker in html_doc:
        start = html_doc.index(marker)
        end = html_doc.index('</section>', start) + len('</section>')
        html_doc = html_doc[:start] + html_doc[end:]
    html_doc = html_doc.replace(
        "function secretAdmin(){if($('admin'))go('admin');}",
        'function secretAdmin(){}',
    )
    (DOCS / 'index.html').write_text(html_doc, encoding='utf-8')


if __name__ == '__main__':
    build_data()
    build_html()
    print('OK -> docs/index.html et docs/data.json générés')
    
