"""任せる前に.py　自分の直しの記録をAIに渡して続きを任せてよいかを、自分の原稿で確かめます。
このファイルは、どこへも送信しません。AIへの貼り付けは、ご自分のいつもの画面でします。Python 3.10 以降だけで動きます。

1) フォルダに、直した原稿を6組以上置きます。次のどれでも、混ざっていてもかまいません。
     変更履歴が残っている Word（春号.docx）　…　1つで前と後の両方を読み取ります
     前と後の2つ（春号_前.txt と 春号_後.txt、または .docx どうし）
2) python 任せる前に.py 作る フォルダ　　（原稿のフォルダにこのファイルを置いたなら、フォルダの所は . だけ）
     一部の組を試験用に伏せ、残りを記録にした「出題_記録あり.txt」と、記録を付けない「出題_記録なし.txt」を作ります。
3) 二つを、それぞれ新しい会話でAIに貼り、返事を 答え_記録あり.txt、答え_記録なし.txt に保存します。
4) python 任せる前に.py 数える フォルダ
"""
import difflib, random, re, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from unicodedata import normalize
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(errors='replace')
CJK = '一-龥々ぁ-んァ-ヴー'
def cells(s):  # 日本語は1字、英語などは1語、記号は1つずつ
    return re.findall(rf"[{CJK}]|[^\W{CJK}]+(?:['’][^\W{CJK}]+)*|[^\s\w]", s)
def cut(a, b):
    keep = set()
    for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks(): keep.update(range(i, i + n))
    return set(range(len(a))) - keep
def work(a, b):
    """追加・削除・置換を各1とした最小回数。Myers のビット並列法で編集距離を求める。"""
    if a == b: return 0
    if len(a) > len(b): a, b = b, a
    if not a: return len(b)
    positions = {}
    for i, token in enumerate(a):
        positions[token] = positions.get(token, 0) | (1 << i)
    # 距離表の隣り合う行の差が +1 / -1 になる位置をビットで持つ。
    up, down = -1, 0
    score, last = len(a), 1 << (len(a) - 1)
    for token in b:
        match = positions.get(token, 0)
        vertical = match | down
        horizontal = (((match & up) + up) ^ up) | match
        plus = down | ~(horizontal | up)
        minus = horizontal & up
        score += bool(plus & last) - bool(minus & last)
        plus, minus = (plus << 1) | 1, minus << 1
        up = minus | ~(vertical | plus)
        down = plus & vertical
    return score
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def word(p):  # Word の本文を、変更履歴の前と後の両方で返す（コメント・脚注・ヘッダーは読まない）
    def walk(e, side):
        t = e.tag.replace(W, '')
        if t in ('rt', 'instrText') or e.tag.endswith('}Fallback'): return ''  # ルビ、目次などの命令、図形の二重の控え
        if t in ('ins', 'moveTo') and side == 0 or t in ('del', 'moveFrom') and side == 1: return ''
        if t in ('t', 'delText'): return e.text or ''
        if t in ('tab',): return '\t'
        if t in ('br', 'cr'): return '\n'
        return ''.join(walk(c, side) for c in e if c.tag not in (W + 'pPr', W + 'rPr')) + ('\n' if t == 'p' else '')
    try:
        with zipfile.ZipFile(p) as z:
            if z.getinfo('word/document.xml').file_size > 50_000_000: sys.exit(f'{p.name} は大きすぎます。')
            raw = z.read('word/document.xml')
    except (zipfile.BadZipFile, KeyError):
        sys.exit(f'{p.name} を開けませんでした。パスワード付き、または壊れた Word ファイルでないか確かめてください。')
    if b'<!DOCTYPE' in raw[:2000]: sys.exit(f'{p.name} は読めない形の Word です。')
    try:
        body = ET.fromstring(raw).find(W + 'body')
    except ET.ParseError:
        sys.exit(f'{p.name} の中身を読み取れませんでした。Word で開き直して .docx で保存し直してください。')
    if body is None: sys.exit(f'{p.name} に本文が見つかりませんでした。')
    return walk(body, 0).strip(), walk(body, 1).strip()
def read(p):
    if p.suffix.lower() == '.docx': return word(p)[1]
    raw = p.read_bytes()
    for code in ('utf-8-sig', 'cp932', 'utf-16'):
        try: return raw.decode(code).replace('\r\n', '\n').replace('\r', '\n').strip()
        except UnicodeError: pass
    sys.exit(f'{p.name} の文字が読めません。UTF-8 で保存し直してください。')
def strip_fence(s):  # AI が返事全体を ``` で囲った場合に外す
    lines = s.strip().splitlines()
    if lines and lines[0].lstrip().startswith('```'): lines = lines[1:]
    if lines and lines[-1].strip().startswith('```'): lines = lines[:-1]
    return '\n'.join(lines).strip()
def pairs(d):
    P = {}
    by_lower = {p.name.lower(): p for p in sorted(d.iterdir()) if p.is_file()}
    for p in sorted(d.iterdir()):
        if not p.is_file(): continue
        suf = p.suffix.lower()
        if suf == '.doc': print(f'{p.name} は古い形の Word なので読めません。.docx で保存し直してください。')
        if suf not in ('.txt', '.docx') or p.name.startswith(('~$', '出題_', '答え_')): continue
        if p.stem.endswith('_前'):
            q = next((by_lower[(p.stem[:-1] + '後' + x).lower()] for x in ('.txt', '.docx') if (p.stem[:-1] + '後' + x).lower() in by_lower), None)
            if q:
                a, b = read(p), read(q)
                if not cells(a): print(f'{p.name} の本文が空なので、使いません。'); continue
                P[p.stem[:-2]] = (a, b)
            else:
                print(f'{p.name} の対になる「{p.stem[:-1]}後」が見つからないため、使いません。')
        elif suf == '.docx' and not p.stem.endswith('_後'):
            a, b = word(p)
            if not cells(a): print(f'{p.name} の本文が空なので、使いません。'); continue
            if a != b: P[p.stem] = (a, b)
            else: print(f'{p.name} には変更履歴が残っていないので、使いません。')
    if len(P) < 6: sys.exit(f'前と後がそろった原稿が {len(P)} 組です。6組以上置いてください。')
    return P
def split(P):  # 同じフォルダなら、いつも同じ組を伏せる
    n = sorted(P); random.Random('|'.join(n)).shuffle(n); k = max(2, round(len(n) / 3)); return sorted(n[:k]), sorted(n[k:])
def make(d):
    P = pairs(d); test, show = split(P); q = '\n\n'.join(f'=== {n} ===\n{P[n][0]}' for n in test)
    end = '\n\n返事は、次の見出しをそのまま使い、直した後の全文だけを順に書いてください。直す所が無ければ元の文をそのまま写してください。説明は要りません。\n' + '\n'.join(f'=== {n} ===' for n in test) + '\n\n--- ここから直す文章 ---\n' + q + '\n'
    rec = '\n\n'.join(f'[{n}] 直す前\n{P[n][0]}\n[{n}] 直した後\n{P[n][1]}' for n in show)
    ask = 'あなたは、ある人の代わりに文章を直します。最後にある文章を、その人が直すように直してください。その人が変えそうな所は思い切って変え、残しそうな所は残してください。'
    (d / '出題_記録あり.txt').write_text(ask + '\n次は、その人がこれまでに文章を直した記録です。\n\n--- 記録 ---\n' + rec + end, encoding='utf-8')
    (d / '出題_記録なし.txt').write_text(ask + '\nその人は、経験のある編集者です。記録はありません。' + end, encoding='utf-8')
    print(f'記録に使う組 {len(show)}、伏せた組 {len(test)}：{"、".join(test)}\n出題_記録あり.txt と 出題_記録なし.txt を作りました。別々の新しい会話に貼ってください。')
def count(d):
    P = pairs(d); test, _ = split(P); got = {}; rows = {}; back = []; todo = {}
    asked = d / '出題_記録なし.txt'  # 「作る」の後で原稿が増減・改名・変更されたら、古い返事を数えない
    if asked.is_file() and not read(asked).endswith('\n\n'.join(f'=== {n} ===\n{P[n][0]}' for n in test)):
        sys.exit('「作る」の後で原稿が変わっています。「作る」からやり直し、新しい出題をAIに貼ってください（元に戻せば、今の返事をそのまま数えられます）。')
    # 濁点が分かれたファイル名と、AIが返した見出しを照合する。本文は変えない。
    names = {normalize('NFC', n): n for n in test}
    if len(names) != len(test):
        sys.exit('見出しが重なる原稿があります。別々の番号を付けて「作る」からやり直してください。')
    for kind in ('記録あり', '記録なし'):
        f = next((p for p in sorted(d.iterdir()) if p.is_file() and p.name.lower() == f'答え_{kind}.txt'), None)
        if f is None:
            dup = next((p for p in sorted(d.iterdir()) if p.is_file() and p.name.lower() == f'答え_{kind}.txt.txt'), None)
            if dup is not None:
                print(f'答え_{kind}.txt が見つかりません（{dup.name} になっています。末尾の .txt を1つ消してください）。')
            else:
                print(f'答え_{kind}.txt がまだありません。')
            continue
        body = strip_fence(read(f))
        part = re.split(r'(?m)^[\s*#]*=+\s*(.+?)\s*=+[\s*]*$', body)
        got[kind] = {}
        for i in range(1, len(part) - 1, 2):
            name = names.get(normalize('NFC', part[i].strip()))
            if name is not None:
                got[kind][name] = strip_fence(part[i + 1])
        miss = [n for n in test if not got[kind].get(n)]
        if miss: print(f'{f.name} に {"、".join(miss)} の返事が見つかりません。見出し（=== 名前 ===）が残っているか確かめてください。')
        for n in test:  # 途中で切れた返事を「消した」と数えない
            if got[kind].get(n) and len(cells(got[kind][n])) < .5 * min(len(cells(x)) for x in P[n]): print(f'{f.name} の {n} は、返事が半分より短いので数えません。途中で切れていないか確かめてください。'); got[kind][n] = ''
    both = [n for n in test if got and all(g.get(n) for g in got.values())]
    if not both: sys.exit(f'数えられる返事がありません（伏せた {len(test)} 組すべて未判定）。上の案内を直してから、もう一度数えてください。')
    if len(got) == 1: print(f'答え_{next(iter(got))}.txt だけで数えます。')
    if len(both) < len(test): print(f'未判定 {len(test) - len(both)} 組。返事がそろった {"、".join(both)} だけで数えます。')
    for kind, g in got.items():
        t = [0, 0, 0, 0]
        for n in both:
            a = cells(P[n][0]); me, ai = cut(a, cells(P[n][1])), cut(a, cells(g[n])); v = (len(a), len(me), len(ai), len(me & ai)); mine = cells(P[n][1]); todo.setdefault(n, {})[kind] = work(cells(g[n]), mine); todo[n]['そのまま'] = work(a, mine); t = [x + y for x, y in zip(t, v)]; rows.setdefault(n, {})[kind] = v; run = []
            if kind != '記録あり': continue
            for i in sorted(ai - me) + [None]:
                if run and (i is None or i != run[-1] + 1): back.append((len(run), n, a, run)); run = []
                if i is not None: run.append(i)
        rows.setdefault('合計', {})[kind] = tuple(t)
    print('\n左から：AIが消した所のうち、あなたも消していた割合｜あなたが消した所のうち、AIも消した割合｜あなたが残したのにAIが消した量（元の千字・千語あたり）')
    for n in [*both, '合計']:
        for kind, (N, m, a, c) in rows[n].items(): print(f'{n}・{kind}　{100 * c / a if a else 0:.0f}%（{c}/{a}）｜{100 * c / m if m else 0:.0f}%（{c}/{m}）｜{1000 * (a - c) / N:.0f}')
    N, m, *_ = next(iter(rows['合計'].values())); print(f'（でたらめに消しても、左の割合は {100 * m / N:.0f}% になります。あなたが元の文の {100 * m / N:.0f}% を消しているためです）')
    f1 = lambda v: 2 * v[3] / (v[1] + v[2]) if v[1] + v[2] else 1.0
    if len(got) == 2:
        s = {k: f1(v) for k, v in rows['合計'].items()}; up = sum(f1(rows[n]['記録あり']) > f1(rows[n]['記録なし']) for n in both)
        print(f'\n消した所の一致（0〜100。加えた言葉の良し悪しは見ていません）：記録あり {100 * s["記録あり"]:.0f}、記録なし {100 * s["記録なし"]:.0f}。伏せた {len(both)} 組のうち {up} 組で、記録ありの方が近い。\n近くなっても、AIがあなたらしさを覚えたとは限りません。別の人の記録でも近くなることがあります。伏せた組が少ないうちは、1組の出来で大きく動きます。')
    size = sum(len(cells(P[n][0])) for n in both)
    labels = {'そのまま': 'AIに直させない', '記録なし': 'AI・記録なし', '記録あり': 'AI・記録あり'}
    keys = [k for k in labels if k in todo[both[0]]]
    totals = {k: sum(todo[n][k] for n in both) for k in keys}
    print('\n組ごとの手直し（回数）　' + ' → '.join(labels[k] for k in keys))
    for n in both:
        print(f'{n}：' + ' → '.join(str(todo[n][k]) for k in keys))
    print('合計：' + ' → '.join(str(totals[k]) for k in keys))
    w = {k: 1000 * totals[k] / size for k in keys}
    print('\nあなたの仕上がりにそろえるまでの手直し（千字・千語あたり）：' + '、'.join(f'{labels[k]} {w[k]:.0f}' for k in keys))
    if '記録あり' in w:
        less = sum(todo[n]['記録あり'] < todo[n]['そのまま'] for n in both)
        diff = totals['記録あり'] - totals['そのまま']
        change = 'と同じです' if not diff else f"より{abs(diff)}回" + ('減ります' if diff < 0 else '増えます')
        print(f'記録を見せたAIで手直しが減ったのは、採点した {len(both)} 組のうち {less} 組です。合計では、AIに直させない時{change}。')
        print('別の言い方でもよい所まで、あなたの文に戻す数え方です。言い換えを受け入れられるか目で確かめてください。')
    if back:
        print('\nあなたが残したのに、記録を見たAIが消した所（長い順に10か所。言い換えられた所も含む）')
        J = lambda z: ''.join(x if re.match(rf'[{CJK}]|[^\w]', x) else ' ' + x for x in z).strip()
        for _, n, a, r in sorted(back, key=lambda x: -x[0])[:10]: print(f'・{n}：…{J(a[max(0, r[0] - 10):r[0]])}【{J([a[i] for i in r])}】{J(a[r[-1] + 1:r[-1] + 11])}…')
if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('作る', '数える') or not Path(sys.argv[2]).is_dir(): sys.exit(__doc__)
    {'作る': make, '数える': count}[sys.argv[1]](Path(sys.argv[2]))
