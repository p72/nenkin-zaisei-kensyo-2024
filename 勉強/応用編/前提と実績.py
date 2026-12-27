"""note記事「2024年財政検証の前提と実績」の画像4枚を作る。
使い方: python3 -I 前提と実績.py <001286770.zip> <出力先フォルダ>
財政検証側の数字は公表Excelから読む。実績は出典を付けて下に直書き。
"""
import io, sys, zipfile
import openpyxl
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
SRC, OUT = sys.argv[1], sys.argv[2]
INK, SUB, LINE, ACT, PRE = '#191919', '#666666', '#dddddd', '#257de0', '#b9bec6'
NAMES = ['高成長実現', '成長型経済\n移行・継続', '過去30年\n投影', '1人当たり\nゼロ成長']
CREDIT = '非公式の作図（厚生労働省が作成したものではありません）'

# 実績（兆円）。2024年度末：公的年金財政状況報告（令和6年度）の財政検証ベース 厚生年金304.8＋国民年金14.30
# 2025年度末：それに令和7年度収支決算の増加額42.5136を足した推計
ACT24 = 304.8 + 14.30
ACT25 = ACT24 + 42.5136

z = zipfile.ZipFile(SRC)
fund, econ = {}, {}
for i in z.infolist():
    try: name = i.filename.encode('cp437').decode('cp932')
    except UnicodeError: name = i.filename
    f = name.split('/')[-1]
    if '01財政見通し/' in name and f[:3] in ('01.', '02.', '03.', '04.'):
        wb = openpyxl.load_workbook(io.BytesIO(z.read(i)), data_only=True)
        t = {}
        for s in ('厚生年金', '国民年金'):
            for r in wb[s].iter_rows(min_row=14, values_only=True):
                if isinstance(r[1], int) and r[1] in (2024, 2025): t[r[1]] = t.get(r[1], 0) + r[12]
        fund[int(f[:2]) - 1] = t
    if f == '経済前提一覧.xlsx':
        ws = openpyxl.load_workbook(io.BytesIO(z.read(i)), data_only=True).active
        for r in ws.iter_rows(values_only=True):
            v = [x for x in r if x is not None]
            if v and isinstance(v[0], int) and v[0] >= 2024: econ[v[0]] = v[1:17]
assert len(fund) == 4 and 2034 in econ
P = lambda y, c: econ[y][4*c]       # 物価
W = lambda y, c: econ[y][4*c+1]     # 実質賃金
R = lambda y, c: econ[y][4*c+2]     # 実質運用利回り
N = lambda y, c: ((1+P(y, c)/100)*(1+R(y, c)/100)-1)*100   # 名目運用利回り
pc = lambda v, d=1: ('▲' if round(v, d) < 0 else '') + f'{abs(v):.{d}f}%'

def save(fig, n):
    fig.savefig(f'{OUT}/{n}', dpi=200, facecolor='white'); plt.close(fig)

# 図1 積立金
fig, axs = plt.subplots(1, 2, figsize=(8, 6), sharey=True)
fig.subplots_adjust(left=.03, right=.97, top=.76, bottom=.21, wspace=.08)
for ax, y, a, lab in ((axs[0], 2024, ACT24, '実績'), (axs[1], 2025, ACT25, '実績\n（推計）')):
    v = [fund[c][y] for c in range(4)] + [a]
    ax.bar(range(5), v, width=.72, color=[PRE]*4 + [ACT])
    for k, x in enumerate(v):
        ax.text(k, x + 5, f'{x:.1f}' if not (y == 2025 and k == 4) else f'約{x:.0f}', ha='center', fontsize=12.5,
                color=INK, weight='bold' if k == 4 else 'normal')
    ax.set_xticks(range(5), ['高成長\n実現', '成長型', '過去\n30年', 'ゼロ\n成長', lab], fontsize=11, color=INK)
    ax.set_title(f'{y}年度末', fontsize=14, color=INK, pad=8)
    ax.set_ylim(0, 400); ax.set_yticks([]); ax.tick_params(length=0)
    for s in ('top', 'left', 'right'): ax.spines[s].set_visible(False)
    ax.spines['bottom'].set_color(LINE)
fig.text(.03, .935, '積立金は、4ケースすべての見通しを上回る', fontsize=18, weight='bold', color=INK)
fig.text(.03, .875, '厚生年金＋国民年金（共済などを含む、時価・兆円）　灰色＝財政検証の見通し', fontsize=11.5, color=SUB)
fig.text(.03, .025, '出典：厚生労働省「令和6年財政検証」詳細結果、年金数理部会「公的年金財政状況報告（令和6年度）」、\n'
         '「令和7年度収支決算の概要」。2025年度末は319.1兆円に決算の増加額42.5兆円を足した筆者推計。\n' + CREDIT, fontsize=8.5, color=SUB, linespacing=1.5)
save(fig, '前提と実績_積立金.png')

def table(fn, title, sub, head, rows, foot, widths, h, hl=None):
    fig = plt.figure(figsize=(8, h)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 8); ax.set_ylim(h, 0); ax.axis('off')
    ax.text(.25, .45, title, fontsize=18, weight='bold', color=INK, va='center')
    ax.text(.25, .85, sub, fontsize=11, color=SUB, va='center')
    xs = [.25]
    for w in widths: xs.append(xs[-1] + w)
    top, hh, rh = 1.15, .72, .56
    if hl is not None:
        n = sum(1 for r in rows if len(r) > 1)*rh + sum(1 for r in rows if len(r) == 1)*.42
        ax.add_patch(Rectangle((xs[hl], top), widths[hl], hh + n, color='#e8f1fc', lw=0))
    for k, t in enumerate(head):
        ax.text((xs[k]+xs[k+1])/2 if k else xs[0], top + hh/2, t, fontsize=11.5, color=INK, weight='bold', va='center', ha='center' if k else 'left', linespacing=1.25)
    y = top + hh; ax.plot([.25, xs[-1]], [y, y], color=INK, lw=1)
    for r in rows:
        if len(r) == 1:
            ax.text(.25, y + .24, r[0], fontsize=11, color=ACT, weight='bold', va='center'); y += .42; continue
        for k, t in enumerate(r):
            ax.text((xs[k]+xs[k+1])/2 if k else xs[0], y + rh/2, t, fontsize=12 if k else 11.5, color=INK, va='center',
                    ha='center' if k else 'left', weight='bold' if k == hl else 'normal', linespacing=1.2)
        y += rh; ax.plot([.25, xs[-1]], [y, y], color=LINE, lw=.8)
    ax.text(.25, y + .15, foot + '\n' + CREDIT, fontsize=8.5, color=SUB, va='top', linespacing=1.5)
    save(fig, fn)

C = range(4); L = 2034
table('前提と実績_4ケースの前提.png', '財政検証の4つのケース：長期の前提と結果', '長期＝2034年度以降。人口は4ケースとも同じ中位の前提', [''] + NAMES, [
    ['経済の前提'],
    ['物価上昇率'] + [pc(P(L, c)) for c in C],
    ['実質賃金上昇率'] + [pc(W(L, c)) for c in C],
    ['実質運用利回り'] + [pc(R(L, c)) for c in C],
    ['賃金を上回る利回り'] + [pc(econ[L][4*c+3]) for c in C],
    ['TFP上昇率'] + ['1.4%', '1.1%', '0.5%', '0.2%'],
    ['働く人の前提'],
    ['労働参加'] + ['進展', '進展', '漸進', '現状'],
    ['2040年の就業者数'] + ['6,734万人', '6,734万人', '6,375万人', '5,768万人'],
    ['結果'],
    ['実質経済成長率'] + ['1.6%', '1.1%', '▲0.1%', '▲0.7%'],
    ['最終的な所得代替率'] + ['56.9%', '57.6%', '50.4%', '下の注'],
    ['給付調整の終了'] + ['2039年度', '2037年度', '2057年度', '−'],
], 'ゼロ成長は、国民年金の積立金が2059年度に尽き、その後の所得代替率は37〜33%程度。\n'
   '2024年度の所得代替率は61.2%。TFP＝全要素生産性（技術進歩などによる伸び）。\n出典：厚生労働省「令和6（2024）年財政検証結果の概要」',
   [1.9, 1.4, 1.4, 1.4, 1.4], 10.35)

yr = lambda f, y: [pc(f(y, c)) for c in C]
table('前提と実績_足元.png', '足元の前提と実績：物価・賃金・利回り', '財政検証は2033年度まで、年ごとに前提を置いている', ['年度'] + NAMES + ['実績'], [
    ['物価上昇率'],
    ['2024'] + yr(P, 2024) + ['2.7%'],
    ['2025'] + yr(P, 2025) + ['3.2%'],
    ['2026'] + yr(P, 2026) + ['2.5% ※1'],
    ['実質賃金上昇率'],
    ['2024'] + yr(W, 2024) + ['▲0.6%'],
    ['2025'] + yr(W, 2025) + ['▲0.1% ※2'],
    ['2026'] + yr(W, 2026) + ['1.1% ※2'],
    ['名目運用利回り'],
    ['2024'] + yr(N, 2024) + ['0.7%'],
    ['2025'] + yr(N, 2025) + ['15.9% ※3'],
], '物価の実績は暦年の値。 ※1 2026年11月の前年同月比。 ※2 毎月勤労統計（総合CPIで実質化）の値で、\n'
   '財政検証の賃金とは測り方が違う目安。2026年は10月の前年同月比。 ※3 厚生年金勘定だけの値。\n'
   '前提の名目利回りは、物価と実質利回りから計算。出典は記事の末尾',
   [.8, 1.3, 1.35, 1.25, 1.35, 1.45], 9.35, hl=5)

# 見出し画像（noteの推奨 1280×670）
fig = plt.figure(figsize=(6.4, 3.35)); fig.patch.set_facecolor('white')
fig.text(.06, .80, '年金の積立金、', fontsize=24, weight='bold', color=INK)
fig.text(.06, .62, '国の想定より約40兆円多い', fontsize=24, weight='bold', color=ACT)
fig.text(.06, .47, '2024年財政検証の「前提」と「いま」を比べた', fontsize=12.5, color=SUB)
ax = fig.add_axes([.06, .08, .88, .31]); ax.axis('off'); ax.set_xlim(0, 480); ax.set_ylim(1.6, -.6)
for k, (t, v, c, s) in enumerate((('想定', fund[1][2025], PRE, f'{fund[1][2025]:.0f}兆円'), ('実績', ACT25, ACT, f'約{ACT25:.0f}兆円（推計）'))):
    ax.barh(k, v*.8, left=42, height=.7, color=c)
    ax.text(0, k, t, fontsize=12, va='center', color=INK); ax.text(42 + v*.8 + 6, k, s, fontsize=12, va='center', color=INK, weight='bold')
save(fig, '前提と実績_見出し.png')
for y in (2024, 2025): print(y, [round(fund[c][y], 1) for c in C], {2024: ACT24, 2025: ACT25}[y], [round({2024: ACT24, 2025: ACT25}[y]-fund[c][y], 1) for c in C])
