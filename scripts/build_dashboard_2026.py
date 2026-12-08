"""Write the 2026 dashboard at the default alpha (3.92), using the V10 page as the presentation template.
Usage: python -I scripts/build_dashboard_2026.py LEGACY_HTML MODELS_CSV SUMMARY_JSON OUT_HTML

Changes from V10: Norwegian model and ballot weighting at alpha = 3.92; new 'Residents, no land (α = 0)' mode; the change tile
splits the Norwegian-model change into a residents-versus-voters part and a land part; critical alpha in the race
inspector; rewritten methodology with chamber thresholds. Maps, layout and holdovers are V10's.
"""
import sys, os, json, math, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import pandas as pd
from norboard import ALPHA_DEFAULT

def num(x):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else float(x)

def records(legacy_data, models):
    m = {(r.office, r.race): r for r in models.itertuples(index=False)}
    out = []
    for r in legacy_data:
        x = m[(r['office'], r['race'])]
        rec = dict(r)
        rec['weighted_margin'] = num(x.M2)
        rec['ballot_weighted_margin'] = num(x.M3)
        rec['population_margin'] = num(x.M1)
        rec['critical_alpha'] = num(x.crit_M2)
        rec['winner_alpha0'] = x.winner_alpha0 if isinstance(x.winner_alpha0, str) else ''
        rec['winner_after_crit'] = x.winner_after_crit if isinstance(x.winner_after_crit, str) else ''
        if r['outcome'] != 'won':
            for k in ('weighted_margin', 'ballot_weighted_margin', 'population_margin', 'critical_alpha'):
                rec[k] = None
        rec['actual_margin'] = num(x.actual)
        out.append(rec)
    return out

def seg_at(curve, a):
    return next(s for s in curve if s['alpha_from'] <= a < s['alpha_to'])

def thresholds(curve, maj):
    rows, prev = [], None
    for s in curve:
        st = 'Democratic majority' if s['D'] >= maj else ('Republican majority' if s['R'] >= maj else 'no majority')
        if st != prev:
            rows.append((s['alpha_from'], s, st)); prev = st
    return rows

def methodology_html(summary):
    sc = summary['seat_curves']
    def comp(o, a):
        s = seat_curves_val(sc[o], a)
        extra = f" · {s['O']} other" if s['O'] else ''
        return f"D {s['D']} · R {s['R']}{extra}"
    def seat_curves_val(c, a):
        return c[-1] if math.isinf(a) else seg_at(c, a)
    rows = ''.join(f"<tr><td>{o}</td><td>{comp(o, 0.0)}</td><td>{comp(o, 1.8)}</td><td>{comp(o, ALPHA_DEFAULT)}</td><td>{comp(o, math.inf)}</td></tr>"
                   for o in ('House', 'Senate', 'Governor'))
    th = []
    for o, maj in (('House', 218), ('Senate', 51), ('Governor', 26)):
        t = thresholds(sc[o], maj)
        th.append(f"<li><b>{o}</b>: " + '; '.join(
            (f"{st} from α = {a:.2f}" if a > 0 else st + ' at α = 0') + f" ({s['D']}–{s['R']}{'–' + str(s['O']) if s['O'] else ''})"
            for a, s, st in t) + '</li>')
    lam_no = summary['norway_lambda'] * 100; lam_18 = summary['us_lambda_at_1.8'] * 100
    return f"""function methodology(){{$('methodology').innerHTML=`<section class="panel methodcopy"><small>NORBOARD · METHODOLOGY</small><h1>The Norwegian model</h1><p>Norway shares the seats of its parliament between 19 constituencies using a distribution figure of one point per inhabitant plus 1.8 points per square kilometre (Constitution, Article 57). NorBoard keeps every American district and office as it is, with a single winner, so land can only change how much each local area's votes count inside a contest. It is an analogue of the Norwegian principle, not a simulation of Norway's electoral system.</p><h2>1. Actual results</h2><p>Each recorded ballot counts equally. The margin is the difference between the two leading candidates' shares, in percentage points.</p><h2>2. Residents, no land (α = 0)</h2><div class=formula>Wᵢ = Pᵢ</div><p>Each local area i (county, county part within a House district, or Alaska state House district) counts by its resident population Pᵢ, split in proportion to its own vote shares. This removes differences in turnout. Residents include children, non-citizens and people who did not vote, as Norway's inhabitant count does.</p><h2>3. Norwegian model</h2><div class=formula>Wᵢ = Pᵢ + α Aᵢ,   α = {ALPHA_DEFAULT}</div><div class=formula>Sⱼ = Σᵢ Wᵢ (Vᵢⱼ / Vᵢ) / Σᵢ Wᵢ</div><p>Aᵢ is land area in km², Vᵢⱼ the votes for candidate j and Vᵢ all votes in area i. The coefficient α is chosen so that land carries the same share of the total weight as in Norway. With Norway's 2025 figures land is {lam_no:.1f}% of the weight; in the United States the literal 1.8 would give only {lam_18:.1f}%, because the US is more than twice as densely populated. α = {ALPHA_DEFAULT} restores Norway's share. Results at α = 1.8 are kept in the methodology files for reference.</p><h2>4. Change tile</h2><p>The change from actual results to the Norwegian model has two parts: counting residents instead of voters (residents-no-land minus actual), and adding land (Norwegian model minus residents-no-land). Both are shifts in the signed margin between the same two candidates, not changes in vote share.</p><h2>5. Critical α</h2><p>For each contest, the critical α is the smallest positive α at which the Norwegian-model winner differs from the residents-no-land (α = 0) winner. Contests with no critical α keep that winner for every α. Composition of each body, including seats not contested in 2026:</p><table><thead><tr><th></th><th>α = 0</th><th>α = 1.8</th><th>α = {ALPHA_DEFAULT}</th><th>Land only</th></tr></thead><tbody>{rows}</tbody></table><ul>{''.join(th)}</ul><h2>6. Ballot weighting</h2><div class=formula>wᵢ = 1 + α Aᵢ / Pᵢ,   α = {ALPHA_DEFAULT}</div><p>Each recorded ballot is multiplied by its area's weight. Unlike the Norwegian model this keeps differences in turnout. It is a sensitivity test.</p>"""

MODE_LABELS = [('actual_margin', 'Actual'), ('population_margin', 'Residents, no land (α = 0)'),
               ('weighted_margin', f'Norwegian model (α = {ALPHA_DEFAULT})'),
               ('ballot_weighted_margin', f'Ballot weighting (α = {ALPHA_DEFAULT})')]


def _party(r, m):
    """Mirror of the page's JavaScript party(r, m)."""
    if r['outcome'] != 'won' or r.get(m) is None:
        return 'N'
    return r['actual_party'] if r[m] >= 0 else r['other_party']


def static_fallback(recs, page):
    """Plain-HTML summary placed in the page and removed by the page's own script. It is what a viewer that does not
    run JavaScript (for example a phone's file preview) shows; its numbers come from the same records as the page."""
    from html import escape as e
    hold = {}
    for name in ('holdsen', 'holdgov'):
        i = page.index(name + '=') + len(name) + 1
        hold[name], _ = json.JSONDecoder().raw_decode(page, i)
    held = {'Senate': [p for v in hold['holdsen'].values() for p in v], 'Governor': list(hold['holdgov'].values()),
            'House': []}

    def tally(o, m):
        t = {'D': 0, 'R': 0, 'O': 0, 'N': 0}
        for r in recs:
            if r['office'] == o:
                p = _party(r, m)
                t[p if p in t else 'O'] += 1
        for p in held[o]:
            t[p] += 1
        return t

    th = 'style="text-align:left;padding:4px 8px;border-bottom:1px solid #3a4d6b"'
    td = 'style="padding:3px 8px;border-bottom:1px solid #22324b;white-space:nowrap"'
    out = ['<section id="nb-static" style="padding:18px 4%;max-width:1500px;margin:auto">',
           '<p style="background:#2a3d5c;color:#edf3ff;padding:10px 14px;border-left:4px solid #e0b65d">This is the plain summary. '
           'Maps, filters and the race inspector need JavaScript: open this file in a web browser (Safari, Chrome, '
           'Firefox or Edge) rather than a file preview to see the full dashboard.</p>',
           '<h2>Balance of power (including seats not contested in 2026)</h2>',
           f'<div style="overflow-x:auto"><table style="border-collapse:collapse"><tr><th {th}>Body</th><th {th}>Model</th><th {th}>Dem</th>'
           f'<th {th}>Rep</th><th {th}>Other</th><th {th}>Unresolved</th></tr>']
    for o in ('House', 'Senate', 'Governor'):
        for m, lab in MODE_LABELS:
            t = tally(o, m)
            out.append(f'<tr><td {td}>{o}</td><td {td}>{e(lab)}</td><td {td}>{t["D"]}</td><td {td}>{t["R"]}</td>'
                       f'<td {td}>{t["O"]}</td><td {td}>{t["N"]}</td></tr>')
    out.append('</table></div>')

    def fmt(r, m):
        if r['outcome'] != 'won' or r.get(m) is None:
            return '—'
        return f'{_party(r, m)} +{abs(r[m]):.2f}'

    for o in ('House', 'Senate', 'Governor'):
        rows = sorted((r for r in recs if r['office'] == o), key=lambda r: r['race'])
        n = sum(_party(r, 'weighted_margin') != _party(r, 'actual_margin') for r in rows
                if r['outcome'] == 'won' and r.get('weighted_margin') is not None)
        out.append(f'<h2>{o}: contested races ({n} change winner under the Norwegian model)</h2>'
                   f'<p class="muted">Margins in percentage points between the recorded top two candidates. '
                   f'Bold rows change winner under the Norwegian model.</p>'
                   f'<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px"><tr>'
                   f'<th {th}>Race</th><th {th}>Leader (actual)</th><th {th}>Runner-up</th>'
                   + ''.join(f'<th {th}>{e(l)}</th>' for _, l in MODE_LABELS) + f'<th {th}>Critical α</th></tr>')
        for r in rows:
            ch = (r['outcome'] == 'won' and r.get('weighted_margin') is not None
                  and _party(r, 'weighted_margin') != _party(r, 'actual_margin'))
            w = ' style="font-weight:700;background:rgba(224,182,93,.28)"' if ch else ''
            ca = r.get('critical_alpha')
            out.append(f'<tr{w}><td {td}>{e(r["race"])}</td><td {td}>{e(r["actual_leader"])} '
                       f'({e(r["actual_party"])})</td><td {td}>{e(r["other_candidate"] or "")} '
                       f'({e(r["other_party"])})</td>' + ''.join(f'<td {td}>{fmt(r, m)}</td>' for m, _ in MODE_LABELS)
                       + f'<td {td}>{"—" if ca is None else f"{ca:.2f}"}</td></tr>')
        out.append('</table></div>')
    out.append('</section>')
    return ''.join(out)


def main():
    legacy, models_csv, summary_json, out = sys.argv[1:5]
    s = open(legacy, encoding='utf-8').read()
    models = pd.read_csv(models_csv, dtype={'race': str})
    summary = json.load(open(summary_json))
    i = s.index('const data=') + len('const data=')
    data, end = json.JSONDecoder().raw_decode(s, i)
    s = s[:i] + json.dumps(records(data, models), ensure_ascii=False, separators=(',', ':'), allow_nan=False) + s[end:]

    def rep(a, b):
        nonlocal s
        assert s.count(a) == 1, (a[:60], s.count(a))
        s = s.replace(a, b)

    rep("const modes={actual_margin:'Actual results',weighted_margin:'Norwegian model',ballot_weighted_margin:'Ballot weighting'};",
        f"const modes={{actual_margin:'Actual results',population_margin:'Residents, no land (α = 0)',weighted_margin:'Norwegian model (α = {ALPHA_DEFAULT})',ballot_weighted_margin:'Ballot weighting (α = {ALPHA_DEFAULT})'}};")
    a = s.index('function swingTile(r){'); b = s.index('\n', a)
    s = s[:a] + ("function swingTile(r){if(!valid(r,'actual_margin')||!valid(r,'weighted_margin')||!valid(r,'population_margin'))"
                 "return '<div class=\"panel swingtile\"><small>CHANGE · NORWEGIAN MODEL VS ACTUAL</small><h2>Unavailable</h2></div>';"
                 "const part=(label,d)=>{let p=d>=0?r.actual_party:r.other_party,c=p==='D'?'#1767c5':p==='R'?'#bd3024':'#65528a';"
                 "return `<div style=\"display:flex;justify-content:space-between;gap:10px;margin:6px 0\"><span>${label}</span>"
                 "<b style=\"color:${c};white-space:nowrap\">${Math.abs(d)<.005?'0.00':esc(p)+' +'+Math.abs(d).toFixed(2)} pp</b></div>`};"
                 "let dp=r.population_margin-r.actual_margin,dl=r.weighted_margin-r.population_margin,ca=r.critical_alpha;"
                 "return `<div class=\"panel swingtile\"><small>CHANGE · NORWEGIAN MODEL VS ACTUAL</small>"
                 "${part('Counting residents instead of voters',dp)}${part('Adding land',dl)}${part('<b>Total</b>',dp+dl)}"
                 "<small>${ca==null?'No value of α changes the α = 0 winner ('+esc(r.winner_alpha0)+').':"
                 "'Critical α = '+ca.toFixed(2)+': below it '+esc(r.winner_alpha0)+' wins; above it '+esc(r.winner_after_crit)+' wins.'}"
                 " Shifts in the signed margin, not in vote share.</small></div>`}") + s[b:]
    rep("${Object.keys(modes).map(m=>`${m==='ballot_weighted_margin'?swingTile(r):''}",
        "${Object.keys(modes).map(m=>`${m==='ballot_weighted_margin'?swingTile(r):''}")
    a = s.index('function methodology(){'); b = s.index('<h2>5. Alaska', a)
    s = s[:a] + methodology_html(summary) + '<h2>7. Alaska' + s[b + len('<h2>5. Alaska'):]
    rep('<h2>6. Data and limitations</h2>', '<h2>8. Data and limitations</h2>')
    rep('Only the recorded top two candidates are compared;', 'Only the recorded top two candidates are compared;')
    rep('<title>NorBoard | 2026 midterms (rebuilt)</title>', '<title>NorBoard | 2026 midterms (rebuilt)</title>')
    rep('Model compares the recorded top two candidates only.',
        f'Model compares the recorded top two candidates only. Norwegian model and ballot weighting use α = {ALPHA_DEFAULT}.')
    # plain-HTML fallback for viewers that do not run JavaScript; the page's script removes it
    recs = json.JSONDecoder().raw_decode(s, s.index('const data=') + len('const data='))[0]
    rep('</header>', '</header>' + static_fallback(recs, s))
    rep('<script>\nconst data=', "<script>\ntry{document.getElementById('nb-static').remove()}catch(e){}\nconst data=")
    open(out, 'w', encoding='utf-8').write(s)
    print('wrote', out, len(s))

if __name__ == '__main__':
    main()
