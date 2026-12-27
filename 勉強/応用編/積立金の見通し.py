"""04「厚生年金の積立金は、100年後に699兆円か21兆円か」の図とデータを作る。
データは https://www.mhlw.go.jp/content/001286770.zip （厚生労働省、2024年財政検証の詳細結果）。
使い方: python3 -I 積立金の見通し.py <001286770.zip> <画像の出力先> <CSVの出力先>
"""
import csv, io, sys, zipfile
import openpyxl
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
SRC, OUT, CSV = sys.argv[1:4]
CASES = {'01': ('高成長実現', '#257de0'), '02': ('成長型経済移行・継続', '#f47230'),
         '03': ('過去30年投影', '#00b894'), '04': ('1人当たりゼロ成長', '#f2a600')}
z = zipfile.ZipFile(SRC)
data = {}
for i in z.infolist():
    try: name = i.filename.encode('cp437').decode('cp932')
    except UnicodeError: name = i.filename
    f = name.split('/')[-1]
    if '01財政見通し/' not in name or f[:2] not in CASES: continue
    ws = openpyxl.load_workbook(io.BytesIO(z.read(i)), data_only=True)['厚生年金']
    assert CASES[f[:2]][0][-4:] in f or f[:2] == '04', f
    rows = {}
    for r in ws.iter_rows(min_row=17, values_only=True):
        if isinstance(r[1], int):
            # 名目、2024年度価格、積立度合。「・」は公表値なし
            rows[r[1]] = [v if isinstance(v, (int, float)) else None for v in r[12:15]]
    assert list(rows) == list(range(2024, 2121)), f
    data[f[:2]] = rows
assert len(data) == 4

with open(f'{CSV}/積立金の見通し.csv', 'w', newline='', encoding='utf-8-sig') as fp:
    w = csv.writer(fp)
    w.writerow(['年度'] + [f'{CASES[k][0]}_{m}' for k in sorted(data)
               for m in ('名目_兆円', '2024年度価格_兆円', '積立度合_年分')])
    for y in range(2024, 2121):
        w.writerow([y] + ['' if v is None else round(v, 3) for k in sorted(data) for v in data[k][y]])

SOURCE = ('出典：厚生労働省「令和6(2024)年財政検証」詳細結果等の財政見通し（人口は中位）より作成。非公式の図。\n'
          '国共済・地共済・私学共済と厚生年金基金の代行部分を含む。2025年の法改正は反映していない。')

def panel(ax, col, unit, ymax, fmt, dy, step=10):
    for k in sorted(data):
        name, c = CASES[k]
        p = [(y, v[col]) for y, v in data[k].items() if v[col] is not None]
        ax.plot(*zip(*p), color=c, lw=2.2, solid_capstyle='round')
        x, v = p[-1]
        ax.plot(x, v, 'o', color=c, ms=8, mec='white', mew=1.5, clip_on=False, zorder=5)
        if x == 2120:
            ax.annotate(f'{name}\n{fmt.format(v)}{unit}', (x, v), (11, dy.get(k, 0)), textcoords='offset points',
                        va='center', fontsize=11, color='#191919', annotation_clip=False)
        else:
            ax.annotate(f'{name}\n2059年度 {fmt.format(v)}{unit}（ここで国民年金の\n積立金がなくなり、以降は公表値なし）', (x, v),
                        (0, -14), textcoords='offset points', va='top', ha='center', fontsize=10, color='#191919')
    ax.set_xlim(2024, 2120); ax.set_ylim(0, ymax)
    ax.set_xticks([2024] + list(range(2020 + step, 2121, step)))
    ax.grid(axis='y', color='#e6e6e6', lw=.8); ax.set_axisbelow(True)
    for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
    ax.tick_params(length=0, labelsize=10.5, colors='#555555', pad=6)
    ax.set_xlabel('年度', color='#555555')

# 2面を左右に並べた1枚
fig, axs = plt.subplots(1, 2, figsize=(17, 7), dpi=200)
fig.subplots_adjust(left=.035, right=.885, top=.76, bottom=.15, wspace=.36)
panel(axs[0], 1, '兆円', 800, '{:.0f}', {'01': -9, '02': 9}, 20)
panel(axs[1], 2, '年分', 25, '{:.1f}', {'01': -9, '02': 9}, 20)
for ax, t, u in ((axs[0], '積立金', '年度末、兆円。賃金上昇率で割り戻した2024年度価格'),
                 (axs[1], '積立度合', '前年度末の積立金が、その年度の支出の何年分にあたるか')):
    ax.text(0, 1.105, t, transform=ax.transAxes, fontsize=14, weight='bold', color='#191919')
    ax.text(0, 1.045, u, transform=ax.transAxes, fontsize=11, color='#555555')
fig.text(.018, .935, '厚生年金（被用者年金）の積立金の見通し（2024〜2120年度）', fontsize=19, weight='bold', color='#191919')
fig.text(.018, .025, SOURCE, fontsize=9.5, color='#666666')
fig.savefig(f'{OUT}/積立金の見通し_積立金と積立度合.png', facecolor='white')
plt.close(fig)


# ここから下は厚生年金シートの全項目を使う図
INK, SUB, GRID = '#191919', '#666666', '#e6e6e6'
C = {k: v[1] for k, v in CASES.items()}
N = {k: v[0] for k, v in CASES.items()}
CREDIT = '出典：厚生労働省「令和6(2024)年財政検証」詳細結果等の財政見通し（人口は中位）より作成。非公式の図。'
D = {}
for i in z.infolist():
    try: name = i.filename.encode('cp437').decode('cp932')
    except UnicodeError: name = i.filename
    f = name.split('/')[-1]
    if '01財政見通し/' in name and f[:3] in ('01.', '02.', '03.', '04.'):
        ws = openpyxl.load_workbook(io.BytesIO(z.read(i)), data_only=True)['厚生年金']
        D[f[:2]] = {r[1]: r for r in ws.iter_rows(min_row=17, values_only=True) if isinstance(r[1], int)}
assert len(D) == 4
num = lambda v: isinstance(v, (int, float))
def save(fig, n): fig.savefig(f'{OUT}/{n}', dpi=200, facecolor='white'); plt.close(fig)

# 見出し画像（1280×670）
fig = plt.figure(figsize=(6.4, 3.35)); ax = fig.add_axes([.06, .08, .66, .40])
for k in ('02', '03'):
    p = [(y, r[13]) for y, r in D[k].items()]
    ax.plot(*zip(*p), color=C[k], lw=3, solid_capstyle='round', clip_on=False)
    ax.annotate(f'{p[-1][1]:.0f}兆円', p[-1], (10, 0), textcoords='offset points', va='center', fontsize=17, weight='bold', color=INK, annotation_clip=False)
ax.set_xlim(2024, 2120); ax.set_ylim(0, 720); ax.set_yticks([]); ax.set_xticks([2024, 2070, 2120], ['2024', '2070', '2120'])
ax.tick_params(length=0, labelsize=9, colors=SUB)
for s in ('top', 'left', 'right'): ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color('#bbbbbb')
fig.text(.06, .82, '厚生年金の積立金、100年後は', fontsize=20, weight='bold', color=INK)
fig.text(.06, .645, '699兆円か、21兆円か', fontsize=24, weight='bold', color='#257de0')
fig.text(.06, .54, '2024年財政検証の見通しを2120年度までグラフに', fontsize=10.5, color=SUB)
save(fig, '積立金の見通し_見出し.png')

# 図2 年度別の表
Y = [2024, 2040, 2060, 2080, 2100, 2120]
fig, ax = plt.subplots(figsize=(8, 5)); fig.subplots_adjust(left=.03, right=.97, top=.80, bottom=.15)
ax.set_xlim(0, 100); ax.set_ylim(5, 0); ax.axis('off')
X = [45 + 10.4 * j for j in range(6)]
for x, y in zip(X, Y): ax.text(x + 1.5, .5, f'{y}', ha='right', va='center', fontsize=12.5, color=SUB)
for i, k in enumerate(sorted(D), 1):
    ax.plot([0, 100], [i, i], color='#cccccc' if i == 1 else GRID, lw=1)
    ax.plot(1.2, i + .5, 'o', color=C[k], ms=9)
    ax.text(3.5, i + .5, N[k], va='center', fontsize=12.5, color=INK)
    for x, y in zip(X, Y):
        v = D[k][y][13]
        ax.text(x + 1.5, i + .5, f'{v:.0f}' if num(v) else '―', ha='right', va='center', fontsize=14,
                color=INK if num(v) else SUB, weight='bold' if y == 2120 else 'normal')
fig.text(.03, .92, '厚生年金の年度末積立金（ケース別）', fontsize=17, weight='bold', color=INK)
fig.text(.03, .855, '兆円。賃金上昇率で割り戻した2024年度価格', fontsize=11, color=SUB)
fig.text(.03, .035, CREDIT + '\n「―」は公表値なし（2059年度に国民年金の積立金がなくなるため）。', fontsize=8.5, color=SUB, linespacing=1.5)
save(fig, '積立金の見通し_ケース別の表.png')

# 図3 賃金総額に対する支出と、運用以外の収入
fig, ax = plt.subplots(figsize=(8, 6)); fig.subplots_adjust(left=.075, right=.97, top=.80, bottom=.16)
ys = list(range(2024, 2121))
for k, dy, va in (('02', -8, 'top'), ('03', 12, 'bottom')):
    v = [100 * D[k][y][7] / D[k][y][15] for y in ys]
    ax.plot(ys, v, color=C[k], lw=2.4)
    ax.annotate(f'支出（{N[k]}）', (2066, v[42]) if k == '02' else (2050, v[26]), (8 if k == '02' else -2, dy), textcoords='offset points',
                ha='left' if k == '02' else 'right', va=va, fontsize=11.5, color=INK)
    w = [100 * (D[k][y][2] - D[k][y][5]) / D[k][y][15] for y in ys]
    ax.plot(ys, w, color=C[k], lw=1.6, ls=(0, (4, 2.5)))
ax.text(2092, 22.7, '保険料と国庫負担など（破線、2ケース）', ha='center', va='top', fontsize=11.5, color=INK)
ax.set_xlim(2024, 2120); ax.set_ylim(20, 33); ax.set_xticks([2024, 2040, 2060, 2080, 2100, 2120])
ax.set_yticks(range(20, 33, 2), [f'{t}%' for t in range(20, 33, 2)])
ax.grid(axis='y', color=GRID, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0, labelsize=10.5, colors='#555555')
for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
fig.text(.03, .93, '低成長だと、支出が早く重くなる', fontsize=17, weight='bold', color=INK)
fig.text(.03, .87, '厚生年金の支出と、運用収入を除く収入。加入者の賃金総額（標準報酬総額）に対する割合', fontsize=10.5, color=SUB)
fig.text(.03, .035, CREDIT + '\n縦軸は20%から始まる。割合は公表値から計算。', fontsize=8.5, color=SUB, linespacing=1.5)
save(fig, '積立金の見通し_支出の重さ.png')

