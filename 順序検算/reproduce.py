"""Recompute and verify every headline number in README.md from counts.json. Standard library only:  python -I reproduce.py"""
import json, math, random, sys
from collections import defaultdict
from pathlib import Path
C = json.loads((Path(__file__).parent / 'counts.json').read_text(encoding='utf-8'))
T975 = {4: 2.776, 5: 2.571, 6: 2.447, 7: 2.3646, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069}
def interval(v):
    n = len(v); m = sum(v) / n; s = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1) / n); return m, m - T975[n - 1] * s, m + T975[n - 1] * s
def people(name, S, least=5):
    n = sum(x[0] for x in S.values()); v = [(x[1] - x[2]) / x[0] for x in S.values() if x[0] >= least]; t = interval(v)
    h, u = sum(x[1] for x in S.values()) / n, sum(x[2] for x in S.values()) / n
    print('%-44s %4d words, %2d people: hesitated %.3f, untouched %.3f, difference %+.3f [%+.3f, %+.3f], above 0: %d' % (name, n, len(v), h, u, *t, sum(x > 0 for x in v))); return n, len(v), h, u, t
checks = []
def expect(label, got, want, tol=5e-4):
    if abs(got - want) > tol: checks.append(f'{label}: got {got:.6f}, expected {want:.6f}')
print('1. Do OTHER professionals cut the words one professional removed for a moment and put back?')
p_res = {}
for k, S in C['hesitation_vs_people'].items(): p_res[k] = people(k, S)
n_h, np_h, h_r, u_r, t_h = p_res['other 11 colleagues']
expect('hesitation words', n_h, 444, 0); expect('hesitation people', np_h, 18, 0)
expect('hesitated rate', h_r, 0.181, 0.0006); expect('untouched rate', u_r, 0.105, 0.0006)
expect('hesitation diff', t_h[0], 0.082, 0.0006); expect('hesitation lo', t_h[1], 0.054, 0.0006); expect('hesitation hi', t_h[2], 0.110, 0.0006)
print('\n2. Does an AI with no record cut them more, too?')
for k, S in C['hesitation_vs_ai'].items(): people(k, S)
print('\n3. Does showing the order of revisions bring the AI closer to that person than to the colleague?')
ST = C['agreement']; ENG = sorted({k.split('|')[0] for k in ST}); PAIR = list(dict.fromkeys(tuple(k.split('|')[1:3]) for k in ST)); DOC = {l: sorted(next(v for k, v in ST.items() if k.split('|')[1] == l)[0], key=int) for l, _ in PAIR}
def G(k, docs):
    g = defaultdict(lambda: [0, 0, 0, 0])
    for d in docs:
        for h, z in ST[k][0][d].items():
            for j in range(4): g[h][j] += z[j]
    return 1000 * sum(z[3] - z[1] * z[2] / z[0] for z in g.values() if z[0]) / max(1, sum(z[0] for z in g.values()))
def rate(j): return lambda k, docs: 1000 * sum(ST[k][1][d][j] for d in docs) / max(1, sum(ST[k][1][d][0] for d in docs))
def gain(f, e, docs, what):
    r = []
    for l, a in PAIR:
        x = {c: f('|'.join((e, l, a, c)), docs[l]) for c in ('F', 'F2', 'O')}
        r.append({'O-F': x['O'] - (x['F'] + x['F2']) / 2, 'F-F2': x['F'] - x['F2'], 'F': (x['F'] + x['F2']) / 2}[what])
    return r
def mean3(f, docs, what): return [sum(z) / len(z) for z in zip(*(gain(f, e, docs, what) for e in ENG))]
top = sum(G('|'.join((ENG[0], l, a, 'top')), DOC[l]) for l, a in PAIR) / len(PAIR); print('ceiling (the person in place of the AI): %.1f words per 1000' % top)
expect('ceiling G', top, 156.6, 0.06)
R = random.Random(2026); draws = [{l: [R.choice(DOC[l]) for _ in DOC[l]] for l in DOC} for _ in range(400)]
ag_res = {}
for label, f in (('agreement beyond the colleague', G), ('same cuts as the person', rate(1)), ('cuts the person did not make', rate(2))):
    for what, name in (('F', 'before/after record'), ('O-F', 'adding the order of revisions'), ('F-F2', 'same prompt twice (noise)')):
        t = interval(mean3(f, DOC, what)); b = sorted(sum(v) / len(v) for v in (mean3(f, d, what) for d in draws))
        ag_res[label, what] = (t, (b[10], b[389]))
        print('%-31s %-30s %+7.2f  people [%+.2f, %+.2f]  documents [%+.2f, %+.2f]' % (label, name, *t, b[10], b[389]))
t_f, _ = ag_res['agreement beyond the colleague', 'F']
t_o, b_o = ag_res['agreement beyond the colleague', 'O-F']
t_n, _ = ag_res['agreement beyond the colleague', 'F-F2']
expect('G before/after', t_f[0], 6.50, 0.01); expect('G order mean', t_o[0], 0.93, 0.01)
expect('G order people lo', t_o[1], -1.85, 0.01); expect('G order people hi', t_o[2], 3.71, 0.01)
expect('G order docs lo', b_o[0], -1.01, 0.01); expect('G order docs hi', b_o[1], 2.90, 0.01)
expect('G noise', t_n[0], 0.75, 0.01)
for e in ENG: print('  %-10s adding the order: %+.2f [%+.2f, %+.2f]' % (e, *interval(gain(G, e, DOC, 'O-F'))))
print('\n4. Who is closer to the person: a colleague, or an AI?  And is the rework smaller than editing the raw draft?')
Q = C['stand_in']; pairs = list(dict.fromkeys(k.rsplit('|', 1)[0] for k in Q)); col = lambda n, j: [sum(v[n][j] for k, v in Q.items() if k.rsplit('|', 1)[0] == p) / 2 for p in pairs]
levels = {}
for n in next(iter(Q.values())):
    vals = tuple(sum(col(n, j)) / len(pairs) for j in range(3)); levels[n] = vals
    print('%-40s same cuts %.3f | same added words %.3f | rework per 1000 words %.0f' % (n, *vals))
expect('nothing changed rework', levels['nothing changed'][2], 222, 0.6)
expect('colleagues same cuts', levels['colleagues'][0], 0.382, 0.0006); expect('colleagues rework', levels['colleagues'][2], 303, 0.6)
expect('closest colleague same cuts', levels['closest colleague, chosen in hindsight'][0], 0.503, 0.0006)
expect('AI own same cuts', levels['AI, own record'][0], 0.507, 0.0006); expect('AI own rework', levels['AI, own record'][2], 275, 0.6)
expect('gemini rework', levels['gemini: own record'][2], 241, 0.6); expect('opus rework', levels['opus: own record'][2], 255, 0.6); expect('codex-mid rework', levels['codex-mid: own record'][2], 330, 0.6)
differences = {}
for j, lab in ((0, 'same cuts'), (1, 'same added words'), (2, 'rework')):
    for b in ('nothing changed', 'colleagues', 'colleagues, similar volume', 'closest colleague, chosen in hindsight', 'AI, no record', "AI, partner's record"):
        if j < 2 and b == 'nothing changed': continue
        d = [x - y for x, y in zip(col('AI, own record', j), col(b, j))]; t = interval(d)
        differences[b, j] = t
        print('%-17s AI with own record minus %-38s %+8.3f [%+.3f, %+.3f], %d of 8 pairs above 0' % (lab, b, *t, sum(x > 0 for x in d)))
        if (lab, b) == ('same cuts', 'colleagues'): expect('diff same cuts vs colleagues', t[0], 0.124, 0.0006)
        if (lab, b) == ('same cuts', 'closest colleague, chosen in hindsight'): expect('diff same cuts vs closest', t[0], 0.003, 0.0006)
        if (lab, b) == ('rework', 'nothing changed'): expect('diff rework vs raw', t[0], 53.6, 0.1)
for e, want_less in (('opus', 0), ('gemini', 3), ('codex-mid', 0)):
    less = sum(v[f'{e}: own record'][2] < v['nothing changed'][2] for v in Q.values())
    expect(f'{e} less rework count', less, want_less, 0)
    print('  %-10s own record: rework above the raw draft %+.1f [%+.1f, %+.1f]; people with less rework: %d of 16' % (e, *interval([x - y for x, y in zip(col(f'{e}: own record', 2), col('nothing changed', 2))]), less))
# Compare the two printed tables at their displayed precision, including interval endpoints.
readme = (Path(__file__).parent / 'README.md').read_text(encoding='utf-8-sig')
rows = [[s.strip() for s in line.strip('|').split('|')]
        for line in readme.replace('**', '').replace('−', '-').splitlines() if line.startswith('|')]
def check_row(key, title, values):
    if rows.count([title, *values]) != 1:
        checks.append(f'README table mismatch: {key}, {len(values)} columns')
closest = 'closest colleague, chosen in hindsight'
partner = "AI, partner's record"
for key, title in [
    ('nothing changed', '何も直さない機械訳'), ('colleagues', '同僚のプロ11人の平均'),
    ('colleagues, similar volume', '直す量が近い同僚だけの平均'), (closest, 'いちばん近かった同僚1人（後から選ぶ）'),
    ('AI, no record', 'AI・記録なし'), (partner, 'AI・別の人の記録'),
    ('AI, own record', 'AI・本人の記録'), ('AI, own record + order', 'AI・本人の記録と順序')]:
    cuts, added, edits = levels[key]
    check_row(key, title, [f'{cuts:.3f}', f'{added:.3f}', f'{edits:.0f}'])
def band(values, digits):
    m, lo, hi = (f'{v:+.{digits}f}' for v in values)
    return f'{m}［{lo}, {hi}］'
for key, title in [('nothing changed', '何も直さない機械訳'), ('colleagues', '同僚の平均'),
                   (closest, 'いちばん近かった同僚1人'), ('AI, no record', 'AI・記録なし'), (partner, 'AI・別の人の記録')]:
    cuts = '' if key == 'nothing changed' else band(differences[key, 0], 3)
    check_row(key, title, [cuts, band(differences[key, 2], 1)])
if checks: sys.exit('FAIL:\n  ' + '\n  '.join(checks))
print('README tables: 8 levels and 5 comparisons matched.')
print('\nPASS: all headline figures in README.md reproduced from counts.json.')
