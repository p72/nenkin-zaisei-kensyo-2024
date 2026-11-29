#!/usr/bin/env python3
"""厚生年金（被用者年金）への国庫負担を、年2兆円減らしたらどうなるか（思考実験・非公式）。

検証/実行/run_pipeline.sh の KOKKO レバーの「一部削減」（KOKKO_RITU・KOKKO_GAKU、
検証/実行/patches/kokko-cut.patch）で④⑤を流し、現行制度（000）と並べる。
減らした国庫負担の分は、現行制度と同じしくみ（報酬比例のマクロ経済スライドを延ばす）で
2120年度に均衡させる。国民年金勘定（基礎年金の水準）は動かない。

  予備番号 801  2027年度から、被用者年金4制度の国庫負担を一定の割合だけ減らす。
                割合は、現行制度の2027年度の国庫負担のうち2兆円に当たる分（以後は国庫負担と一緒に伸びる）
  予備番号 802  2027年度から、被用者年金4制度の国庫負担を毎年度 名目2兆円ずつ減らす（額は据え置き）

使い方（リポジトリの直下で。通常試算 000 が流してあること）
  python3 勉強/応用編/国庫負担の削減.py run 3003         # 過去30年投影で 801・802 を流す
  python3 勉強/応用編/国庫負担の削減.py run 3002         # 成長型経済移行・継続
  python3 勉強/応用編/国庫負担の削減.py report 3003 3002  # 要約の表（Markdown）
  python3 勉強/応用編/国庫負担の削減.py table 3003 3002   # 財政見通し対照表（勉強/応用編/図/）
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


def ritu(case):
    """現行制度の2027年度の国庫負担（4制度計）のうち、2兆円に当たる割合。"""
    return CHO / K.detail(case, "000")[START]["kokko"]


def run(case):
    jobs = (("801", dict(KOKKO_RITU=f"{ritu(case):.12f}")), ("802", dict(KOKKO_GAKU=f"{CHO * 1e4:.0f}")))
    for i, (yobi, extra) in enumerate(jobs):
        env = dict(os.environ, KOKKO=str(START), YOBI=yobi, STEPS="45", **extra)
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
    for yobi in ("000", "801", "802"):
        e = co.read_emp(v, yobi, SH)
        r = co.read_rate(v, yobi, SH)
        out[yobi] = dict(emp=e, rate=r, det=K.detail(case, yobi), owari=owari(case, yobi))
    b = out["000"]
    for yobi in ("801", "802"):
        o = out[yobi]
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
        print(f"\n## {CNAME[case]}ケース（2027年度から国庫負担を減らす）\n")
        print(f"801 の割合：{ritu(case) * 100:.2f}%（2027年度の国庫負担 {b['det'][START]['kokko']:.2f}兆円のうち2兆円）\n")
        print("| | 現行制度 | 定率（2027年度に2兆円） | 定額（毎年度 名目2兆円） |")
        print("|---|---|---|---|")
        g = {k: o[k] for k in ("000", "801", "802")}
        R = lambda k, c: g[k]["rate"][2120][c] * 100  # noqa: E731
        print("| 所得代替率（最終） | " + " | ".join(f"{R(k, '所得代替率'):.1f}%" for k in g) + " |")
        print("| 　うち報酬比例 | " + " | ".join(f"{R(k, '代替率(比例)'):.1f}%" for k in g) + " |")
        print("| 　うち基礎年金 | " + " | ".join(f"{R(k, '代替率(基礎)'):.1f}%" for k in g) + " |")
        print("| 報酬比例の調整終了年度 | " + " | ".join(g[k]["owari"][0] for k in g) + " |")
        print("| 基礎年金の調整終了年度 | " + " | ".join(g[k]["owari"][1] for k in g) + " |")
        print("| 国庫負担の削減（2027〜2120年度、名目の合計） | ― | "
              + " | ".join(f"{g[k]['nom_setsuyaku']:,.0f}兆円" for k in ("801", "802")) + " |")
        print("| 同（2024年度末の価値） | ― | "
              + " | ".join(f"{g[k]['pv_setsuyaku']:,.0f}兆円" for k in ("801", "802")) + " |")
        print("| 報酬比例（独自給付）の減（2024年度末の価値） | ― | "
              + " | ".join(f"{g[k]['pv_kyufu_gen']:,.0f}兆円" for k in ("801", "802")) + " |")
        print("\n| 年度 | 国庫負担：現行 | 定率 | 定額 | 削減額：定率 | 定額 | 所得代替率：現行 | 定率 | 定額 | 比例：現行 | 定率 | 定額 | 積立金：現行 | 定率 | 定額 |")
        print("|---|" + "---|" * 15)
        for y in YEARS:
            k3 = [g[k]["emp"][y]["国庫負担"] for k in g]
            sv = [g[k]["setsuyaku"][y] for k in ("801", "802")]
            rt = [g[k]["rate"][y]["所得代替率"] * 100 for k in g]
            rh = [g[k]["rate"][y]["代替率(比例)"] * 100 for k in g]
            tm = [g[k]["emp"][y]["年度末積立金"] for k in g]
            print(f"| {y} | " + " | ".join(f"{x:.1f}" for x in k3) + " | "
                  + " | ".join(f"{x:.2f}" for x in sv) + " | "
                  + " | ".join(f"{x:.1f}%" for x in rt) + " | " + " | ".join(f"{x:.1f}%" for x in rh) + " | "
                  + " | ".join(f"{x:,.0f}" for x in tm) + " |")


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
}


def table(cases):
    """財政見通し対照表を 勉強/応用編/図/ に書く（make_taishohyo の台帳に一時的に足す）。"""
    _, T = K._modules()
    out = os.path.join(HERE, "図")
    os.makedirs(out, exist_ok=True)
    for case in cases:
        o = keisan(case)
        for yobi, name, label in (("801", "国庫負担2兆円減_定率", "2兆円減（定率）"),
                                  ("802", "国庫負担2兆円減_定額", "2兆円減（定額）")):
            T.SCENARIOS[yobi] = dict(
                name=name, label=label, yobi4=yobi, base=("000", "000", "現行制度"),
                title=f"厚生年金への国庫負担を{START}年度から年2兆円減らした場合（思考実験）",
                desc=NOTE[yobi].format(y=START, p=ritu(case) * 100),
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


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    args = sys.argv[2:] or ["3003", "3002"]
    if cmd == "run":
        for c in args:
            run(c)
    elif cmd == "report":
        report(args)
    elif cmd == "table":
        table(args)
    else:
        sys.exit(__doc__)
