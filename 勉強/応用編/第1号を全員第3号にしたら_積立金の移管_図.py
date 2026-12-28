#!/usr/bin/env python3
"""「第1号を全員第3号にしたら_積立金の移管.md」の図5枚を作る（思考実験・非公式）。

数字は work/ の計算結果から読む（流し方は 第1号を全員第3号にしたら_積立金の移管.py の先頭）。
使い方: python3 勉強/応用編/第1号を全員第3号にしたら_積立金の移管_図.py          # 図
        同 hyo      # 積立金の推移と国庫負担のGDP比の表
"""
import importlib.util, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Noto Sans CJK JP"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "図")


def _load(name, *path):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, *path))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


M = _load("iten", "第1号を全員第3号にしたら_積立金の移管.py")
G = _load("gdp", "基礎年金の赤字国債.py")                              # 名目GDP（推定）
T = _load("hyo", "..", "..", "検証", "3号廃止", "make_taishohyo.py")   # 賃金で割り戻す係数

INK, SUB, KISO, HIREI, GENKO, SHISAN = "#191919", "#666666", "#257de0", "#f47230", "#b9bec6", "#257de0"
CREDIT = "2024年財政検証の計算プログラムに思考実験の設定を足して計算。非公式の図（厚生労働省が作成したものではない）。"
R = {(c, y): M.A.load_run(M.SUURI, c, y, y) for c, _ in M.CASES for y in ("000", "604")}


def clean(ax):
    for s in ("top", "right", "bottom", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0); ax.set_xticks([])


def daitai():
    """所得代替率：現行と試算を、基礎と報酬比例に分けて"""
    fig, ax = plt.subplots(figsize=(8, 5.4), dpi=200)
    fig.subplots_adjust(left=.03, right=.97, top=.76, bottom=.13)
    for i, (c, name) in enumerate(M.CASES):
        ax.text(0, 3 * i - .72, name, fontsize=12.5, weight="bold", color=INK, va="center")
        for j, (y, lab) in enumerate((("000", "現行制度"), ("604", "全員第3号"))):
            t, h, k = R[c, y]["final_rr"]; q = 3 * i + j * .95
            ax.barh(q, k, .72, left=11, color=KISO)
            ax.barh(q, h, .72, left=11 + k + .25, color=HIREI)
            ax.text(0, q, lab, fontsize=11.5, color=INK, va="center")
            ax.text(11 + k / 2, q, f"{k:.1f}", fontsize=12, color="white", ha="center", va="center", weight="bold")
            ax.text(11 + k + h / 2, q, f"{h:.1f}", fontsize=12, color=INK, ha="center", va="center", weight="bold")
            ax.text(11 + k + h + 1, q, f"{t:.1f}%", fontsize=14, color=INK, va="center", weight="bold")
    ax.set_xlim(0, 80); ax.set_ylim(7.5, -1.2); ax.set_yticks([]); clean(ax)
    fig.text(.03, .925, "所得代替率は3ケースとも上がり、伸びるのは基礎年金", fontsize=16, weight="bold", color=INK)
    fig.text(.03, .87, "給付水準の調整が終わったあとの所得代替率（モデル世帯、％）", fontsize=11, color=SUB)
    for x, col, lab in ((.03, KISO, "基礎年金（夫婦2人分）"), (.29, HIREI, "報酬比例")):
        fig.text(x, .81, "■", fontsize=13, color=col); fig.text(x + .026, .812, lab, fontsize=11, color=INK)
    fig.text(.03, .04, CREDIT, fontsize=8.5, color=SUB)
    fig.savefig(os.path.join(OUT, "1号全員3号_移管_所得代替率.png"), facecolor="white"); plt.close(fig)


def futan():
    """2060年度に誰が基礎年金の費用を持つか"""
    fig, axs = plt.subplots(1, 2, figsize=(9, 5.2), dpi=200)
    fig.subplots_adjust(left=.03, right=.97, top=.70, bottom=.13, wspace=.12)
    tk = {k: M.tokubetu(*k)[2060] for k in R}
    vals = (("被用者年金が払う基礎年金拠出金", lambda k: (R[k]["kyo_total"][2060] - R[k]["kn_kyoshutu"][2060]) / 1e12),
            ("国庫負担（基礎年金＋特別国庫負担）", lambda k: (R[k]["kokko_total"][2060] + tk[k]) / 1e12))
    for ax, (title, f) in zip(axs, vals):
        for i, (c, name) in enumerate(M.CASES):
            ax.text(0, 3 * i - .75, name, fontsize=11, color=INK, va="center")
            for j, (y, col) in enumerate((("000", GENKO), ("604", SHISAN))):
                v = f((c, y)); ax.barh(3 * i + j * .85, v, .75, color=col)
                ax.text(v + 1.5, 3 * i + j * .85, f"{v:.1f}", fontsize=12, color=INK, va="center", weight="bold" if j else "normal")
        ax.set_xlim(0, 112); ax.set_ylim(7.3, -1.3); ax.set_yticks([]); clean(ax)
        ax.set_title(title, loc="left", fontsize=12, weight="bold", color=INK)
    fig.text(.03, .925, "費用は、会社員の年金と国庫に回る", fontsize=16, weight="bold", color=INK)
    fig.text(.03, .87, "2060年度、兆円（名目）。被用者年金は厚生年金と共済の合計", fontsize=11, color=SUB)
    for x, col, lab in ((.03, GENKO, "現行制度"), (.16, SHISAN, "第1号を全員第3号に（積立金も移管）")):
        fig.text(x, .805, "■", fontsize=13, color=col); fig.text(x + .023, .807, lab, fontsize=11, color=INK)
    fig.text(.03, .035, CREDIT + "\n拠出金には国庫負担でまかなう分を含むため、左右の額は重なる。足し合わせられない。", fontsize=8.5, color=SUB, linespacing=1.5)
    fig.savefig(os.path.join(OUT, "1号全員3号_移管_負担.png"), facecolor="white"); plt.close(fig)


COL = {"3003": "#00b894", "3002": "#f47230", "3001": "#257de0"}
STY = {"000": ("現行制度", "-", 2.3), "604": ("第1号を全員第3号に（積立金も移管）", (0, (4, 2)), 2.0)}
YS = range(2024, 2121)


def suii():
    """年度ごとの {(ケース, 予備): (厚生年金の積立金, 国民年金の積立金, 国庫負担のGDP比)}。

    積立金は年度末・兆円で、賃金上昇率で割り戻した2024年度価格（財政見通しと同じ作り方）。
    国庫負担は基礎年金分＋特別国庫負担。名目GDPは 基礎年金の赤字国債.py の推定。
    """
    out = {}
    for c, _ in M.CASES:
        kk, g = T.co.read_kakaku(f"{c}-{c}-{c}-{c}", "000", T.BAS), G.gdp(c)
        for y in STY:
            r, tk = R[c, y], M.tokubetu(c, y)
            out[c, y] = ({q: r["kou_tumitate"][q] / 1e4 * kk[2024] / kk[q] for q in YS},
                         {q: r["kn_tumitate"][q] / 1e12 * kk[2024] / kk[q] for q in YS},
                         {q: (r["kokko_total"][q] + tk[q]) / g[q] * 100 for q in YS})
    return out


def sen(ax, S, i, fmt, dy):
    """3ケース×（実線＝現行、破線＝思考実験）。右端に値を書く"""
    for (c, y), v in S.items():
        ax.plot(YS, [v[i][q] for q in YS], color=COL[c], ls=STY[y][1], lw=STY[y][2])
        if dy.get((c, y), 0) is None:
            continue
        ax.annotate(fmt.format(v[i][2120]), (2120, v[i][2120]), (6, dy.get((c, y), 0)), textcoords="offset points",
                    va="center", fontsize=10.5, color=INK, annotation_clip=False)
    ax.set_xlim(2024, 2120); ax.set_xticks([2024, 2040, 2060, 2080, 2100, 2120])
    ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0, labelsize=10, colors="#555555")


def hanrei(fig, y):
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=COL[c], lw=3, label=n) for c, n in M.CASES]
    h += [Line2D([], [], color=SUB, ls=ls, lw=lw, label=n) for n, ls, lw in STY.values()]
    fig.legend(handles=h, loc="upper left", bbox_to_anchor=(.02, y), ncol=5, frameon=False, fontsize=10.5,
               handlelength=2.6, columnspacing=1.5)


def tsumitate(S):
    fig, axs = plt.subplots(1, 2, figsize=(11, 6), dpi=200)
    fig.subplots_adjust(left=.045, right=.945, top=.74, bottom=.13, wspace=.2)
    sen(axs[0], S, 0, "{:.0f}", DY[0]); sen(axs[1], S, 1, "{:.1f}", DY[1])
    axs[1].text(2032, 2.5, "積立金を厚生年金へ移したあと", fontsize=10.5, color=INK)
    axs[0].set_ylim(0, 800); axs[1].set_ylim(0, 16)
    axs[0].set_title("厚生年金（共済を含む）", loc="left", fontsize=12.5, weight="bold", color=INK)
    axs[1].set_title("国民年金（目盛りは左の50分の1）", loc="left", fontsize=12.5, weight="bold", color=INK)
    fig.text(.025, .935, "成長する2ケースでは、厚生年金の積立金が使われる", fontsize=16, weight="bold", color=INK)
    fig.text(.025, .885, "年度末の積立金、兆円。賃金上昇率で割り戻した2024年度価格", fontsize=11, color=SUB)
    hanrei(fig, .872); fig.text(.025, .03, CREDIT, fontsize=8.5, color=SUB)
    fig.savefig(os.path.join(OUT, "1号全員3号_移管_積立金の推移.png"), facecolor="white"); plt.close(fig)


def kokko_gdp(S):
    fig, ax = plt.subplots(figsize=(11, 6), dpi=200)
    fig.subplots_adjust(left=.055, right=.945, top=.78, bottom=.15)
    sen(ax, S, 2, "{:.2f}%", DY[2])
    ax.set_ylim(0, 3); ax.set_yticks([0, .5, 1, 1.5, 2, 2.5, 3], ["0%", "0.5%", "1.0%", "1.5%", "2.0%", "2.5%", "3.0%"])
    fig.text(.025, .935, "国庫負担の増加は、過去30年投影で最大GDPの0.9%分", fontsize=16, weight="bold", color=INK)
    fig.text(.025, .885, "毎年度の国庫負担（基礎年金＋特別国庫負担）の名目GDP比", fontsize=11, color=SUB)
    hanrei(fig, .872)
    fig.text(.025, .03, CREDIT + "\n名目GDPは、2024年度の642.4兆円を財政検証の物価上昇率と実質経済成長率で延ばした推定。",
             fontsize=8.5, color=SUB, linespacing=1.5)
    fig.savefig(os.path.join(OUT, "1号全員3号_移管_国庫負担GDP比.png"), facecolor="white"); plt.close(fig)


# 右端の値が重ならないための縦のずらし（ポイント）。None は書かない
DY = ({("3002", "000"): 4, ("3001", "000"): -4, ("3001", "604"): 21, ("3002", "604"): 20, ("3003", "604"): 9, ("3003", "000"): -2},
      {(c, y): None for c, _ in M.CASES for y in STY},
      {("3002", "604"): 9, ("3001", "604"): 2, ("3003", "000"): -7, ("3002", "000"): -8, ("3001", "000"): -12})


def hyo(S):
    yy = (2024, 2030, 2040, 2060, 2080, 2100, 2120)
    for i, (t, f) in enumerate((("厚生年金の積立金（兆円、2024年度価格）", "{:.0f}"), ("国民年金の積立金（同）", "{:.1f}"),
                                ("国庫負担の名目GDP比（％）", "{:.2f}"))):
        print(f"\n| {t} | " + " | ".join(map(str, yy)) + " |\n|---|" + "---|" * len(yy))
        for (c, y), v in S.items():
            print(f"| {dict(M.CASES)[c]}・{'現行制度' if y == '000' else '全員第3号'} | " + " | ".join(f.format(v[i][q]) for q in yy) + " |")
    for c, n in M.CASES:
        d = {q: S[c, "604"][2][q] - S[c, "000"][2][q] for q in YS}; m = max(d, key=d.get)
        p = {y: max(YS, key=S[c, y][0].get) for y in STY}
        print(f"\n{n}：国庫負担のGDP比の差は {m}年度が最大 {d[m]:.3f}ポイント。厚生年金の積立金の最大は "
              + "、".join(f"{STY[y][0]} {q}年度 {S[c, y][0][q]:.1f}兆円" for y, q in p.items()))


def midashi():
    a, b = (R["3003", y]["final_rr"][0] for y in ("000", "604"))
    fig = plt.figure(figsize=(6.4, 3.35), dpi=200)
    fig.text(.06, .80, "第1号を全員、第3号にしたら", fontsize=20, weight="bold", color=INK)
    fig.text(.06, .60, f"所得代替率 {a:.1f}%→{b:.1f}%", fontsize=24, weight="bold", color=KISO)
    fig.text(.06, .49, "過去30年投影ケース。余った国民年金の積立金は厚生年金へ", fontsize=10.5, color=SUB)
    ax = fig.add_axes([.06, .10, .88, .32])
    for q, y, lab in ((0, "000", "現行"), (1, "604", "試算")):
        t, h, k = R["3003", y]["final_rr"]
        ax.barh(q, k, .72, left=6, color=KISO); ax.barh(q, h, .72, left=6.25 + k, color=HIREI)
        ax.text(0, q, lab, fontsize=12, color=INK, va="center")
        ax.text(6 + k / 2, q, f"基礎 {k:.1f}", fontsize=12, color="white", ha="center", va="center", weight="bold")
        ax.text(6 + k + h / 2, q, f"比例 {h:.1f}", fontsize=12, color=INK, ha="center", va="center", weight="bold")
    ax.set_xlim(0, 64); ax.set_ylim(1.6, -.6); ax.set_yticks([]); clean(ax)
    fig.text(.06, .035, "非公式の思考実験", fontsize=9, color=SUB)
    fig.savefig(os.path.join(OUT, "1号全員3号_移管_見出し.png"), facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    S = suii()
    if "hyo" in sys.argv[1:]:
        hyo(S)
    else:
        daitai(); futan(); tsumitate(S); kokko_gdp(S); midashi()
