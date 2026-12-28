#!/usr/bin/env python3
"""「第1号を全員第3号にしたら_積立金の移管.md」の図3枚を作る（思考実験・非公式）。

数字は work/ の計算結果から読む（流し方は 第1号を全員第3号にしたら_積立金の移管.py の先頭）。
使い方: python3 勉強/応用編/第1号を全員第3号にしたら_積立金の移管_図.py
"""
import importlib.util, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Noto Sans CJK JP"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "図")
_s = importlib.util.spec_from_file_location("iten", os.path.join(HERE, "第1号を全員第3号にしたら_積立金の移管.py"))
M = importlib.util.module_from_spec(_s); _s.loader.exec_module(M)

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
    daitai(); futan(); midashi()
