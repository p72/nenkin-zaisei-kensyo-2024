#!/usr/bin/env python3
"""厚生年金（被用者年金）への国庫負担を、年2兆円減らしたらどうなるか（思考実験・非公式）。

検証/実行/run_pipeline.sh の KOKKO レバーの「一部削減」（KOKKO_RITU・KOKKO_GAKU、
検証/実行/patches/kokko-cut.patch）で④⑤を流し、現行制度（000）と並べる。
減らした国庫負担の分は、現行制度と同じしくみ（報酬比例のマクロ経済スライドを延ばす）で
2120年度に均衡させる。国民年金勘定（基礎年金の水準）は動かない。

  予備番号 801  2027年度から、被用者年金4制度の国庫負担を一定の割合だけ減らす。
                割合は、現行制度の2027年度の国庫負担のうち2兆円に当たる分（以後は国庫負担と一緒に伸びる）
  予備番号 802  2027年度から、被用者年金4制度の国庫負担を毎年度 名目2兆円ずつ減らす（額は据え置き）
  予備番号 803  2027年度から、被用者年金4制度の国庫負担を毎年度 名目GDPの一定割合だけ減らす。
                割合は2027年度の2兆円に当たる分（名目GDPは 基礎年金の赤字国債.py の推定と同じ作り方）
  予備番号 821・822・823  801・802・803 と同じ削り方で、報酬比例の調整を現行制度のまま延ばさない
                （KOKKO_MODE=2。均衡させずに、積立金がいつなくなるかを見る）

使い方（リポジトリの直下で。通常試算 000 が流してあること）
  python3 勉強/応用編/国庫負担の削減.py run 3003         # 過去30年投影で 801・802・803 を流す
  python3 勉強/応用編/国庫負担の削減.py run 3002         # 成長型経済移行・継続
  python3 勉強/応用編/国庫負担の削減.py run 3003 803     # 803 だけ流す
  python3 勉強/応用編/国庫負担の削減.py report 3003 3002  # 要約の表（Markdown）
  python3 勉強/応用編/国庫負担の削減.py table 3003 3002   # 財政見通し対照表（勉強/応用編/図/）
  python3 勉強/応用編/国庫負担の削減.py kiji 3003 3002    # 記事「国庫負担を年2兆円削ったら」の表（GDP比一定）
  python3 勉強/応用編/国庫負担の削減.py zu                 # 記事の図（勉強/応用編/図/国庫負担の削減_*.png）
  python3 勉強/応用編/国庫負担の削減.py run 3003 821 822 823   # 調整を延ばさない場合を流す
  python3 勉強/応用編/国庫負担の削減.py nobasanai 3003     # 調整を延ばさない場合の積立金の行方
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
_s = importlib.util.spec_from_file_location("kokko", os.path.join(HERE, "国庫負担の廃止.py"))
K = importlib.util.module_from_spec(_s)
_s.loader.exec_module(K)
SUURI, SH, LOG = K.SUURI, K.SH, K.LOG
START = 2027
CHO = 2.0                                    # 減らす額（兆円）
ARGS = K.ARGS
CNAME = {"3003": "過去30年投影", "3002": "成長型経済移行・継続", "3001": "高成長実現"}
YEARS = (2027, 2030, 2040, 2050, 2060, 2080, 2100, 2120)
SCEN = (("801", "定率"), ("802", "定額"), ("803", "GDP比一定"))
_g = importlib.util.spec_from_file_location("akaji", os.path.join(HERE, "基礎年金の赤字国債.py"))
G = importlib.util.module_from_spec(_g)
_g.loader.exec_module(G)


def gdp(case, last=2130):
    """名目GDP（兆円、推定）。2120年度より後は2120年度の伸び率で延ばす"""
    g = {y: v / 1e12 for y, v in G.gdp(case).items()}
    for y in range(2121, last + 1):
        g[y] = g[y - 1] * g[2120] / g[2119]
    return g


def gdp_hi(case):
    """803 の割合：2027年度の名目GDPのうち2兆円に当たる割合"""
    return CHO / gdp(case)[START]


def gaku_file(case):
    """803 の年度ごとの削減額のファイル（1行 = 西暦,円）を書いて、そのパスを返す"""
    p = os.path.join(SUURI, "emp", "data", f"kokko-gaku-{case}-803.csv")
    g, h = gdp(case), gdp_hi(case)
    with open(p, "w") as f:
        for y in range(START, 2131):
            f.write(f"{y},{h * g[y] * 1e12:.0f}\n")
    return p


def ritu(case):
    """現行制度の2027年度の国庫負担（4制度計）のうち、2兆円に当たる割合。"""
    return CHO / K.detail(case, "000")[START]["kokko"]


def run(case, yobis=("801", "802", "803")):
    extra = {"801": lambda: dict(KOKKO_RITU=f"{ritu(case):.12f}"),
             "802": lambda: dict(KOKKO_GAKU=f"{CHO * 1e4:.0f}"),
             "803": lambda: dict(KOKKO_GAKU_FILE=gaku_file(case))}
    for a, b in (("821", "801"), ("822", "802"), ("823", "803")):   # 調整を延ばさない（KOKKO_MODE=2）
        extra[a] = (lambda b=b: dict(extra[b](), KOKKO_MODE="2"))
    for i, yobi in enumerate(yobis):
        env = dict(os.environ, KOKKO=str(START), YOBI=yobi, STEPS="45", **extra[yobi]())
        if i > 0:
            env["SKIP_BUILD"] = "1"          # 1回目でパッチ済みのビルドを作る
        subprocess.run([os.path.join(ROOT, "検証", "実行", "run_pipeline.sh"), case] + ARGS[case],
                       env=env, check=True)
        for p in os.listdir(SH):             # 年齢別の詳細（1本130MB超）は使わないので消す
            if p.startswith(f"90nenbe.{case}-") and f"-1120-{yobi}e_" in p:
                os.remove(os.path.join(SH, p))


def owari(case, yobi):
    """⑤のログから、報酬比例・基礎年金の調整終了年度を読む（'-' は均衡しない）"""
    t = open(os.path.join(LOG, f"emp-{case}-{case}-{case}-{case}-1120-{yobi}.log"),
             encoding="utf-8", errors="replace").read()
    m = re.findall(r"調整最終年度 *厚年： *(\d+|-).*?国年： *(\d+|-)", t)
    h, k = m[-1]
    f = lambda s: "均衡せず" if s == "-" else str(2000 + int(s))  # noqa: E731
    return f(h), f(k)


def keisan(case):
    co, _ = K._modules()
    v = f"{case}-{case}-{case}-{case}"
    D = K.discount(case)
    out = {}
    have = [y for y, _ in SCEN if os.path.exists(os.path.join(LOG, f"emp-{v}-1120-{y}.log"))]
    for yobi in ["000"] + have:
        e = co.read_emp(v, yobi, SH)
        r = co.read_rate(v, yobi, SH)
        out[yobi] = dict(emp=e, rate=r, det=K.detail(case, yobi), owari=owari(case, yobi))
    b = out["000"]
    g = gdp(case)
    for yobi in have:
        o = out[yobi]
        o["gdp_hi"] = {y: (b["det"][y]["kokko"] - o["det"][y]["kokko"]) / g[y] * 100 for y in range(START, 2121)}
        o["setsuyaku"] = {y: b["det"][y]["kokko"] - o["det"][y]["kokko"] for y in range(START, 2121)}
        o["kyufu_gen"] = {y: b["det"][y]["kyufu"] - o["det"][y]["kyufu"] for y in range(START, 2121)}
        o["pv_setsuyaku"] = sum(o["setsuyaku"][y] * D[y] for y in range(START, 2121))
        o["pv_kyufu_gen"] = sum(o["kyufu_gen"][y] * D[y] for y in range(START, 2121))
        o["nom_setsuyaku"] = sum(o["setsuyaku"][y] for y in range(START, 2121))
    return out


def report(cases):
    for case in cases:
        o = keisan(case)
        b = o["000"]
        ks = [k for k, _ in SCEN if k in o]
        nm = dict(SCEN)
        print(f"\n## {CNAME[case]}ケース（2027年度から国庫負担を減らす）\n")
        print(f"定率の割合：国庫負担の {ritu(case) * 100:.2f}%（2027年度の国庫負担 {b['det'][START]['kokko']:.2f}兆円のうち2兆円）　"
              f"GDP比一定の割合：名目GDPの {gdp_hi(case) * 100:.4f}%（2027年度の名目GDP {gdp(case)[START]:.1f}兆円のうち2兆円）\n")
        g = {k: o[k] for k in ["000"] + ks}
        print("| | 現行制度 | " + " | ".join(nm[k] for k in ks) + " |")
        print("|---|---|" + "---|" * len(ks))
        R = lambda k, c: g[k]["rate"][2120][c] * 100  # noqa: E731
        print("| 所得代替率（最終） | " + " | ".join(f"{R(k, '所得代替率'):.1f}%" for k in g) + " |")
        print("| 　うち報酬比例 | " + " | ".join(f"{R(k, '代替率(比例)'):.1f}%" for k in g) + " |")
        print("| 　うち基礎年金 | " + " | ".join(f"{R(k, '代替率(基礎)'):.1f}%" for k in g) + " |")
        print("| 報酬比例の調整終了年度 | " + " | ".join(g[k]["owari"][0] for k in g) + " |")
        print("| 基礎年金の調整終了年度 | " + " | ".join(g[k]["owari"][1] for k in g) + " |")
        print("| 2120年度の積立度合 | " + " | ".join(f"{g[k]['emp'][2120]['積立度合']:.1f}" for k in g) + " |")
        print("| 国庫負担の削減（2027〜2120年度、名目の合計） | ― | "
              + " | ".join(f"{g[k]['nom_setsuyaku']:,.0f}兆円" for k in ks) + " |")
        print("| 同（2024年度末の価値） | ― | " + " | ".join(f"{g[k]['pv_setsuyaku']:,.0f}兆円" for k in ks) + " |")
        print("| 報酬比例（独自給付）の減（2024年度末の価値） | ― | "
              + " | ".join(f"{g[k]['pv_kyufu_gen']:,.0f}兆円" for k in ks) + " |")
        print("\n| 年度 | 名目GDP | " + " | ".join(f"削減額：{nm[k]}" for k in ks) + " | "
              + " | ".join(f"GDP比：{nm[k]}" for k in ks) + " | 所得代替率：現行 | "
              + " | ".join(nm[k] for k in ks) + " | 比例：現行 | " + " | ".join(nm[k] for k in ks) + " |")
        print("|---|---|" + "---|" * (4 * len(ks) + 2))
        gd = gdp(case)
        for y in YEARS:
            print(f"| {y} | {gd[y]:,.0f} | " + " | ".join(f"{g[k]['setsuyaku'][y]:.2f}" for k in ks) + " | "
                  + " | ".join(f"{g[k]['gdp_hi'][y]:.3f}%" for k in ks) + " | "
                  + " | ".join(f"{g[k]['rate'][y]['所得代替率'] * 100:.1f}%" for k in g) + " | "
                  + " | ".join(f"{g[k]['rate'][y]['代替率(比例)'] * 100:.1f}%" for k in g) + " |")


def _note(o, yobi):
    """対照表の右下の説明。報酬比例が削られるかどうかで書き分ける"""
    b, c = o["000"], o[yobi]
    if c["pv_kyufu_gen"] > 0.5:
        return ('<b style="font-weight:bold">減らした国庫負担は、報酬比例の給付の削減（マクロ経済スライドの延長）で'
                f"まかなわれる</b>（報酬比例の調整終了 {b['owari'][0]} → {c['owari'][0]}年度。"
                f"2024年度末の価値で、国庫負担の削減 {c['pv_setsuyaku']:.0f}兆円、報酬比例の減 {c['pv_kyufu_gen']:.0f}兆円）。"
                "国民年金（基礎年金の水準）は動かない。")
    t0, t1 = b["emp"][2120]["積立度合"], c["emp"][2120]["積立度合"]
    return ('<b style="font-weight:bold">給付は変わらない。減らした国庫負担は、厚生年金の積立金の余りでまかなわれる</b>'
            f"（2120年度の積立度合 {t0:.1f} → {t1:.1f}。財政均衡に要るのは1.0）。"
            "報酬比例の調整はもともと2024年度で終わっていて、延ばさなくても均衡する。国民年金（基礎年金の水準）は動かない。")


NOTE = {
    "801": "国庫負担の削減（定率）：{y}年度から、厚生年金（被用者年金4制度）への国庫負担を{p:.1f}%減らす"
           "（{y}年度の2兆円に当たる割合。以後は国庫負担と一緒に伸びる）。足りなくなれば、現行制度と同じく"
           "報酬比例のマクロ経済スライドを延ばして2120年度に均衡させる",
    "802": "国庫負担の削減（定額）：{y}年度から毎年度、厚生年金（被用者年金4制度）への国庫負担を名目2兆円減らす"
           "（額は据え置き）。足りなくなれば、現行制度と同じく報酬比例のマクロ経済スライドを延ばして2120年度に均衡させる",
    "803": "国庫負担の削減（GDP比一定）：{y}年度から毎年度、厚生年金（被用者年金4制度）への国庫負担を名目GDPの{h:.3f}%だけ減らす"
           "（{y}年度の2兆円に当たる割合。名目GDPは推定）。足りなくなれば、現行制度と同じく報酬比例のマクロ経済スライドを延ばして"
           "2120年度に均衡させる",
}


def table(cases):
    """財政見通し対照表を 勉強/応用編/図/ に書く（make_taishohyo の台帳に一時的に足す）。"""
    _, T = K._modules()
    out = os.path.join(HERE, "図")
    os.makedirs(out, exist_ok=True)
    for case in cases:
        o = keisan(case)
        for yobi, name, label in (("801", "国庫負担2兆円減_定率", "2兆円減（定率）"),
                                  ("802", "国庫負担2兆円減_定額", "2兆円減（定額）"),
                                  ("803", "国庫負担2兆円減_GDP比一定", "GDP比一定")):
            if yobi not in o:
                continue
            T.SCENARIOS[yobi] = dict(
                name=name, label=label, yobi4=yobi, base=("000", "000", "現行制度"),
                title=f"厚生年金への国庫負担を{START}年度から年2兆円減らした場合（思考実験）",
                desc=NOTE[yobi].format(y=START, p=ritu(case) * 100, h=gdp_hi(case) * 100),
                note=_note(o, yobi),
                note3=f"{label}は、公表された計算プログラムに独自のレバーを加えて計算した"
                      '<b style="font-weight:bold">非公式の思考実験</b>で、厚生労働省の試算ではない。')
            sys.argv = ["make_taishohyo.py", "--case", case, "--yobi", yobi]
            T.main()
            for ext in ("png", "pdf"):
                src = os.path.join(T.HERE, "図", f"対照表_{case}_{yobi}_{name}.{ext}")
                if os.path.exists(src):
                    shutil.move(src, os.path.join(out, f"対照表_{case}_{name}.{ext}"))
            print("移した:", os.path.join(out, f"対照表_{case}_{name}.png"))


def bukka(case):
    """物価の指数（2024年度＝1）。経済前提ファイルの物価上昇率"""
    rows = {int(float(l.split(",")[0])) + 2000: [float(x) for x in l.split(",")]
            for l in open(os.path.join(SUURI, "emp", "data", "u-rev", "econ", f"econ-{case}.csv"))}
    P = {2024: 1.0}
    for y in range(2025, 2121):
        P[y] = P[y - 1] * (1 + rows.get(y, rows[max(rows)])[6] / 100)
    return P


def kiji(cases, yobi="803"):
    """記事の表（Markdown）。削る額の推移・財政見通し対照表・所得代替率・モデル年金額"""
    co, _ = K._modules()
    for case in cases:
        o = keisan(case)
        b, c = o["000"], o[yobi]
        g, P = gdp(case), bukka(case)
        v = f"{case}-{case}-{case}-{case}"
        print(f"\n## {CNAME[case]}ケース・予備番号 {yobi}\n")
        print(f"2027年度の国庫負担 {b['det'][START]['kokko']:.2f}兆円、名目GDP {g[START]:.1f}兆円、削る割合 GDPの {gdp_hi(case) * 100:.4f}%")
        print(f"2027〜31年度の削減額の名目合計 {sum(c['setsuyaku'][y] for y in range(START, 2032)):.1f}兆円、"
              f"2024年度末の価値 {c['pv_setsuyaku']:.1f}兆円、報酬比例の給付の減 {c['pv_kyufu_gen']:.1f}兆円\n")
        print("| 年度 | 名目GDP | 削る額（名目） | 同（2024年度の物価） | GDP比 | 国庫負担に占める割合 |")
        print("|---|---|---|---|---|---|")
        for y in YEARS:
            x = c["setsuyaku"][y]
            print(f"| {y} | {g[y]:,.0f} | {x:.2f} | {x / P[y]:.2f} | {x / g[y] * 100:.3f}% | {x / b['det'][y]['kokko'] * 100:.1f}% |")
        cols = ("収入合計", "保険料収入", "運用収入", "国庫負担", "支出合計", "独自給付", "基礎年金拠出金", "収支差引残", "年度末積立金", "積立度合")
        print("\n| 年度 | | " + " | ".join(cols) + " |")
        print("|---|---|" + "---|" * len(cols))
        for y in (2024, 2027, 2030, 2035, 2040, 2050, 2060, 2080, 2100, 2120):
            for lab, k in (("現行", b), ("削減", c)):
                e = k["emp"][y]
                print(f"| {y if lab == '現行' else ''} | {lab} | " + " | ".join(
                    (f"{e[n]:.2f}" if n == "積立度合" else f"{e[n]:,.1f}") for n in cols) + " |")
        print("\n| 年度 | 所得代替率：現行 | 削減 | 比例：現行 | 削減 | 基礎：現行 | 削減 | モデル年金（月額・万円）：現行 | 削減 | うち比例：現行 | 削減 |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for y in (2024, 2027, 2030, 2035, 2040, 2050, 2060, 2120):
            rb, rc = b["rate"][y], c["rate"][y]
            print(f"| {y} | {rb['所得代替率'] * 100:.1f}% | {rc['所得代替率'] * 100:.1f}% | {rb['代替率(比例)'] * 100:.1f}% | "
                  f"{rc['代替率(比例)'] * 100:.1f}% | {rb['代替率(基礎)'] * 100:.1f}% | {rc['代替率(基礎)'] * 100:.1f}% | "
                  f"{rb['年金額']:.2f} | {rc['年金額']:.2f} | {rb['年金額(比例)']:.2f} | {rc['年金額(比例)']:.2f} |")
        under = [y for y in sorted(c["rate"]) if y >= 2024 and c["rate"][y]["所得代替率"] < 0.5]
        print(f"\n所得代替率が50%を下回る最初の年度：{under[0] if under else 'なし'}　"
              f"調整終了年度 比例 {b['owari'][0]} → {c['owari'][0]}、基礎 {b['owari'][1]} → {c['owari'][1]}")
        nb = co.read_nat(v, "000", os.path.join(SUURI, "bas", "rslt"))
        nc = co.read_nat(v, yobi, os.path.join(SUURI, "bas", "rslt"))
        same = all(nb[y][n] == nc[y][n] for y in nb if y in nc for n in ("国庫負担", "年度末積立金", "保険料収入"))
        print(f"国民年金勘定（④）の国庫負担・保険料・積立金が現行制度と全年度で一致：{same}")


def zu():
    """記事の図：削る額のGDP比（3通り）と、報酬比例の所得代替率"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "IPAPGothic"
    plt.rcParams["axes.unicode_minus"] = False
    INK, INK2, GRID = "#222222", "#666666", "#dddddd"
    col = {"801": "#1f5fae", "802": "#8c8c8c", "803": "#eb6834", "000": "#222222"}
    nm = dict(SCEN)
    fig, axs = plt.subplots(1, 2, figsize=(15, 5.8))
    ys = list(range(START, 2121))
    for case, ls in (("3003", "-"), ("3002", "--")):
        o = keisan(case)
        g = gdp(case)
        for k in ("801", "802", "803"):
            axs[0].plot(ys, [o[k]["setsuyaku"][y] / g[y] * 100 for y in ys], color=col[k], ls=ls, lw=2.2,
                        label=f"{nm[k]}（{CNAME[case]}）")
    axs[0].set_title("削る額の名目GDP比（2027年度はどれも2兆円）", fontsize=12, color=INK)
    axs[0].set_ylabel("%")
    axs[0].set_ylim(0, None)
    axs[0].legend(fontsize=8.8, frameon=False, ncol=2, loc="lower left")
    o = keisan("3003")
    yy = list(range(2024, 2071))
    for k, lab in (("000", "現行制度"), ("801", "定率"), ("802", "定額"), ("803", "GDP比一定")):
        v = [o[k]["rate"][y]["代替率(比例)"] * 100 for y in yy]
        axs[1].plot(yy, v, color=col[k], lw=2.4 if k in ("000", "803") else 1.4, label=lab)
        axs[1].annotate(f"{v[-1]:.1f}%", (yy[-1], v[-1]), xytext=(4, 0), textcoords="offset points",
                        va="center", fontsize=9, color=col[k])
    axs[1].set_title("過去30年投影：報酬比例の所得代替率（モデル世帯）", fontsize=12, color=INK)
    axs[1].set_ylabel("%")
    axs[1].set_xlim(2023, 2076)
    axs[1].legend(fontsize=9, frameon=False, loc="lower left")
    for ax in axs:
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("被用者年金の国庫負担を2027年度から年2兆円削ったら — GDP比一定なら目減りしないぶん、報酬比例の削りがいちばん深い（非公式の推定）",
                 fontsize=12.5, color=INK)
    fig.text(0.01, 0.01, "非公式：2024年財政検証の計算プログラムに独自のレバーを加えた思考実験。厚生労働省の試算ではない。"
             "定率＝2027年度の国庫負担の16.5%（成長型16.3%）、定額＝毎年度名目2兆円、GDP比一定＝名目GDPの0.301%（成長型0.284%）。"
             "\n名目GDPは2024年度の642.4兆円を財政検証の物価上昇率と実質経済成長率で延ばした推定。実線＝過去30年投影、点線＝成長型経済移行・継続。",
             fontsize=7.8, color=INK2, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    out = os.path.join(HERE, "図", "国庫負担の削減_GDP比.png")
    fig.savefig(out, dpi=150, facecolor="white")
    print("書き出し:", out)
    plt.close(fig)
    zu_nobasanai(plt, INK, INK2, GRID)


def zu_nobasanai(plt, INK, INK2, GRID):
    """報酬比例の調整を延ばさない場合の積立度合（過去30年投影）"""
    co, _ = K._modules()
    v = "3003-3003-3003-3003"
    have = [k for k in ("000", "803", "823", "821", "822") if os.path.exists(os.path.join(LOG, f"emp-{v}-1120-{k}.log"))]
    if "823" not in have:
        return
    e = {k: co.read_emp(v, k, SH) for k in have}
    sty = {"000": ("現行制度", "#222222", "-", 2.4), "803": ("GDP比一定・調整を延ばす（2035年度まで）", "#eb6834", "--", 2.0),
           "823": ("GDP比一定・調整を延ばさない", "#eb6834", "-", 2.6), "821": ("定率・延ばさない", "#1f5fae", "-", 1.3),
           "822": ("定額・延ばさない", "#8c8c8c", "-", 1.3)}
    fig, ax = plt.subplots(figsize=(12, 6))
    ys = list(range(2025, 2121))
    for k in have:
        lab, c, ls, lw = sty[k]
        ax.plot(ys, [e[k][y]["積立度合"] for y in ys], color=c, ls=ls, lw=lw, label=lab)
    ax.axhline(1.0, color=INK2, lw=0.9, ls=":")
    ax.axhline(0.0, color=INK, lw=0.8)
    ng = next(y for y in ys if e["823"][y]["年度末積立金"] < 0)
    d1 = next(y for y in ys if e["823"][y]["積立度合"] < 0.995)
    ax.annotate(f"{d1}年度に積立度合が1を下回る\n{ng}年度に積立金がマイナス", (ng, e["823"][ng]["積立度合"]),
                xytext=(-230, -40), textcoords="offset points", fontsize=10, color="#b04a1a",
                arrowprops=dict(arrowstyle="->", color="#b04a1a", lw=1))
    ax.text(2026, 1.15, "財政均衡の条件（最終年度に給付1年分）", fontsize=9, color=INK2)
    ax.set_xlim(2024, 2121)
    ax.set_ylim(-4, 8)
    ax.set_ylabel("積立度合（前年度末の積立金 ÷ その年度の支出、年分）")
    ax.legend(fontsize=9.5, frameon=False, loc="lower left")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(f"過去30年投影：国庫負担を削っても報酬比例の調整を延ばさなかったら — 積立金は{ng}年度に底をつく（非公式の推定）",
                 fontsize=12.5, color=INK)
    fig.text(0.01, 0.01, "非公式：2024年財政検証の計算プログラムに独自のレバー（KOKKO_MODE=2：調整経路は現行制度のまま、均衡させない）を加えた思考実験。"
             "厚生労働省の試算ではない。\n厚生年金（被用者年金4制度計）。2120年度より先は表示していない。積立金がマイナスのあとも計算プログラムは利子を払う形で計算を続ける（現実にはありえない）。",
             fontsize=7.8, color=INK2, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    out = os.path.join(HERE, "図", "国庫負担の削減_延ばさない.png")
    fig.savefig(out, dpi=150, facecolor="white")
    print("書き出し:", out)
    plt.close(fig)


def nobasanai(cases):
    """報酬比例の調整を延ばさない場合（821・822・823）の積立金の行方（Markdown）"""
    co, _ = K._modules()
    for case in cases:
        v = f"{case}-{case}-{case}-{case}"
        e = {k: co.read_emp(v, k, SH) for k in ("000", "803", "821", "822", "823")}
        print(f"\n## {CNAME[case]}ケース：報酬比例の調整を延ばさない場合\n")
        print("| 削り方 | 積立度合が1を下回る年度 | 積立金がマイナスになる年度 | 年度の収支が赤字になる年度 | 2120年度末の積立金（名目） |")
        print("|---|---|---|---|---|")
        for k, lab in (("000", "現行制度"), ("803", "GDP比一定・調整を延ばす"), ("823", "GDP比一定・延ばさない"),
                       ("821", "定率・延ばさない"), ("822", "定額・延ばさない")):
            ys = sorted(y for y in e[k] if 2025 <= y <= 2120)
            d1 = next((y for y in ys if e[k][y]["積立度合"] < 0.995), None)   # 2120年度の1.00（丸め）を除く
            ng = next((y for y in ys if e[k][y]["年度末積立金"] < 0), None)
            df = next((y for y in ys if e[k][y]["収支差引残"] < 0), None)
            print(f"| {lab} | {d1 or 'なし'} | {ng or 'なし（2120年度まで）'} | {df or 'なし'} | {e[k][2120]['年度末積立金']:,.1f}兆円 |")
        print("\n| 年度 | 現行制度 | GDP比一定・延ばさない | 積立度合 | 収支 |")
        print("|---|---|---|---|---|")
        for y in (2040, 2050, 2060, 2070, 2080, 2086, 2087, 2088, 2089, 2090, 2091, 2100, 2120):
            t = e["823"][y]
            print(f"| {y} | {e['000'][y]['年度末積立金']:,.1f} | {t['年度末積立金']:,.1f} | {t['積立度合']:.2f} | {t['収支差引残']:.1f} |")
        y = next(y for y in sorted(e["823"]) if e["823"][y]["年度末積立金"] < 0) + 1
        t = e["823"][y]
        gap = t["支出合計"] - (t["保険料収入"] + t["国庫負担"] + t["その他収入"])
        print(f"\n{y}年度：支出 {t['支出合計']:.1f}、保険料＋国庫負担＋その他 {t['保険料収入'] + t['国庫負担'] + t['その他収入']:.1f}、"
              f"不足 {gap:.1f}兆円（支出の {gap / t['支出合計'] * 100:.1f}%、報酬比例の {gap / t['独自給付'] * 100:.1f}%）")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    args = sys.argv[2:] or ["3003", "3002"]
    if cmd == "run":
        cs = [a for a in args if a in CNAME]
        ys = [a for a in args if a not in CNAME] or ["801", "802", "803"]
        for c in cs:
            run(c, ys)
    elif cmd == "report":
        report(args)
    elif cmd == "table":
        table(args)
    elif cmd == "kiji":
        kiji(args)
    elif cmd == "zu":
        zu()
    elif cmd == "nobasanai":
        nobasanai(args)
    else:
        sys.exit(__doc__)
