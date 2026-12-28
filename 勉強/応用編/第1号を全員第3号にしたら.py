#!/usr/bin/env python3
"""第1号被保険者を全員、第3号にしたら（思考実験・非公式）：記事の表を出す。

原本にないレバー2つを組にして、保険料も年金額も第3号並みにした試算（予備番号 602）を、
現行制度（000）と比べる。実施年度は2027年度。
  ICHIGO（検証/実行/patches/sango-haishi.patch）
    ・国民年金の拠出金算定対象者（納付者ベース）と産休・育休の免除者を 0 にする
      （国民年金の保険料収入も、拠出金の按分の頭数も 0 になる）
    ・第1号被保険者数（未納・免除を含む頭数）を厚生年金の第3号の算定対象者に足す
  ICHIGO_KYUFU（検証/実行/patches/ichigo-kyufu.patch）
    ・③国民年金の第1号の納付状況を、実施年度以降は第3号と同じ「全部納付」にする

使い方（リポジトリの直下で）
  検証/実行/run_pipeline.sh 3003 1 1 0 2 && 検証/実行/run_pipeline.sh 3002 && 検証/実行/run_pipeline.sh 3001
  STEPS=345 YOBI=602 ICHIGO=2027 ICHIGO_KYUFU=1 検証/実行/run_pipeline.sh 3003 1 1 0 2
  SKIP_BUILD=1 STEPS=345 YOBI=602 ICHIGO=2027 ICHIGO_KYUFU=1 検証/実行/run_pipeline.sh 3002
  SKIP_BUILD=1 STEPS=345 YOBI=602 ICHIGO=2027 ICHIGO_KYUFU=1 検証/実行/run_pipeline.sh 3001
  python3 勉強/応用編/第1号を全員第3号にしたら.py
財政見通し対照表（図）は python3 検証/3号廃止/make_taishohyo.py --case 3003 3002 3001 --yobi 602
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SUURI = os.path.join(ROOT, "work", "suuri", "rev2024")
CASES = (("3003", "過去30年投影"), ("3002", "成長型経済移行・継続"), ("3001", "高成長実現"))
START, LAST = 2027, 2120


def _load(name, *path):
    s = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *path))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


A = _load("sango", "検証", "3号廃止", "analyze_sango.py")
G = _load("gdp", "勉強", "応用編", "基礎年金の赤字国債.py")      # 名目GDP（推定）


def kekka(case, yobi):
    """④の結果の収支見通しの表（{年度: {列名: 値}}）。特別国庫の列を読むため"""
    kb = A.read_blocks(os.path.join(SUURI, "bas", "rslt", f"kekka{case}-{case}-{case}-{case}-1120-{yobi}a.csv"))
    h, rows = kb["収支見通し"]
    return {int(r[0]): {h[i]: r[i] for i in range(len(h)) if h[i]} for r in rows if r and r[0] is not None}


def cho(x):
    return x / 1e12


def man(x):
    return x / 1e4


def load(case, yobi):
    r = A.load_run(SUURI, case, yobi, yobi)
    if r is None:
        raise SystemExit(f"★ {case} の {yobi} の出力がない。使い方の手順で流すこと")
    k = kekka(case, yobi)
    r["tokubetu"] = {y: k[y]["国庫（特別国庫）"] for y in range(START - 3, LAST + 1)}
    r["kokko"] = {y: r["kokko_total"][y] + r["tokubetu"][y] for y in r["tokubetu"]}
    r["kou_dogai"] = r["kou_tumitate"][LAST - 1] / r["kou_out"][LAST]
    return r


def table(title, head):
    print(f"\n## {title}\n\n| " + " | ".join(head) + " |\n|" + "---|" * len(head))


def main():
    R = [(n, load(c, "000"), load(c, "602"), G.gdp(c)) for c, n in CASES]
    owari = lambda y: "調整なし" if y <= 2024 else f"{y}年度"

    table("所得代替率（給付水準の調整が終わったあと）", ("", "現行制度", "第1号を全員第3号に"))
    for n, b, x, _ in R:
        f = lambda t: f"{t[0]:.1f}%（比例 {t[1]:.1f}／基礎 {t[2]:.1f}）"
        print(f"| {n} | {f(b['final_rr'])} | {f(x['final_rr'])} |")

    table("調整の終了年度", ("", "現行：基礎／比例", "第1号を全員第3号に：基礎／比例"))
    for n, b, x, _ in R:
        print(f"| {n} | {owari(b['kiso_end'])}／{owari(b['hirei_end'])} | {owari(x['kiso_end'])}／{owari(x['hirei_end'])} |")

    table("動く人数（2027年度、万人）", ("", "第1号被保険者", "算定対象者：第1号", "算定対象者：第3号"))
    for n, b, x, _ in R:
        print(f"| {n} | {man(x['hiho_1go'][START]):,.0f} | {man(b['santei_1go'][START]):,.0f} → {man(x['santei_1go'][START]):,.0f} | "
              f"{man(b['santei_3go'][START]):,.0f} → {man(x['santei_3go'][START]):,.0f} |")

    table("お金の流れ（兆円・名目）", ("", "年度", "国民年金の保険料", "国民年金の拠出金", "厚生年金（4制度計）の拠出金",
                                     "特別国庫負担", "国庫負担（基礎年金＋特別国庫）"))
    for n, b, x, _ in R:
        for y in (2027, 2040, 2060, 2100):
            kou = lambda r: cho(r["kyo_total"][y] - r["kn_kyoshutu"][y])
            f = lambda k: f"{cho(b[k][y]):.1f} → {cho(x[k][y]):.1f}"
            print(f"| {n} | {y} | {f('kn_hoken')} | {f('kn_kyoshutu')} | {kou(b):.1f} → {kou(x):.1f} | {f('tokubetu')} | "
                  f"{f('kokko')}（{cho(x['kokko'][y] - b['kokko'][y]):+.1f}） |")

    table("国庫負担の、現行制度との差", ("", "2060年度（名目）", "2100年度（名目）", "名目GDP比の差の最大"))
    for n, b, x, g in R:
        d = {y: (x["kokko"][y] - b["kokko"][y]) / g[y] * 100 for y in range(START, LAST + 1)}
        m = max(d, key=d.get)
        print(f"| {n} | {cho(x['kokko'][2060] - b['kokko'][2060]):+.1f}兆円 | {cho(x['kokko'][2100] - b['kokko'][2100]):+.1f}兆円 | "
              f"{d[m]:+.1f}ポイント（{m}年度） |")

    table("積立金", ("", "国民年金 2060年度末（兆円・名目）", "国民年金 2120年度末（兆円・名目）", "国民年金の積立度合（2120年度）",
                     "厚生年金の積立度合（2120年度）"))
    for n, b, x, _ in R:
        f = lambda y: f"{cho(b['kn_tumitate'][y]):,.0f} → {cho(x['kn_tumitate'][y]):,.0f}"
        print(f"| {n} | {f(2060)} | {f(LAST)} | {b['kn_dogai_2119']:.1f} → {x['kn_dogai_2119']:.1f} | "
              f"{b['kou_dogai']:.1f} → {x['kou_dogai']:.1f} |")

    # 単身はモデル年金の基礎年金を半分（1人分）にしたもの
    for title, w in (("モデル世帯（会社員の夫40年＋専業主婦の妻）", 1.0), ("単身の会社員（平均賃金で40年加入）", 0.5)):
        table(f"{title}の年金（月額・2024年度の物価）", ("", "年度", "現行：計（基礎／比例）", "第1号を全員第3号に：計（基礎／比例）", "差"))
        for n, b, x, _ in R:
            v = lambda r, y: (man(r["model_kiso"][y]) * w, man(r["model_hirei"][y]))
            f = lambda t: f"{sum(t):.1f}万円（{t[0]:.1f}／{t[1]:.1f}）"
            for y in (2030, 2040, 2050, 2060):
                print(f"| {n} | {y} | {f(v(b, y))} | {f(v(x, y))} | {sum(v(x, y)) - sum(v(b, y)):+.1f}万円 |")
            heru = [y for y in range(START, LAST + 1) if sum(v(x, y)) < sum(v(b, y))]
            print(f"<!-- {n}：現行制度より少ない年度 " + (f"{heru[0]}〜{heru[-1]}（{len(heru)}年度）" if heru else "なし") + " -->")


if __name__ == "__main__":
    main()
