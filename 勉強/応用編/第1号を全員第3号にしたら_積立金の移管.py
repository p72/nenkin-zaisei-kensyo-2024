#!/usr/bin/env python3
"""第1号を全員第3号に（過去の未納・免除も全部納付、余った国民年金の積立金は厚生年金へ）：表と検算（思考実験・非公式）。

予備番号  000 現行制度 / 601 保険料だけ第3号並み / 602 ＋2027年度以降の期間を全部納付
          603 ＋過去の第1号期間も全部納付 / 604 ＋余った積立金を移管（本命） / 605 604で過去分をいまの第1号だけに限る
流し方（ケース 3003 は「3003 1 1 0 2」。000 は通しで先に流しておく。604・605 は最初の1回だけ SKIP_BUILD を外す）
  STEPS=345 YOBI=604 ICHIGO=2027 ICHIGO_KYUFU=1 ICHIGO_KAKO=1 ICHIGO_ITEN=1 検証/実行/run_pipeline.sh 3003 1 1 0 2
  603 は ICHIGO_ITEN なし、605 は ICHIGO_KAKO=2
"""
import importlib.util, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SUURI = os.path.join(ROOT, "work", "suuri", "rev2024")
_s = importlib.util.spec_from_file_location("sango", os.path.join(ROOT, "検証", "3号廃止", "analyze_sango.py"))
A = importlib.util.module_from_spec(_s); _s.loader.exec_module(A)
CASES = (("3003", "過去30年投影"), ("3002", "成長型経済移行・継続"), ("3001", "高成長実現"))
YOBI = ("000", "601", "602", "603", "604", "605")


def tokubetu(case, y):
    b = A.read_blocks(os.path.join(SUURI, "bas", "rslt", f"kekka{case}-{case}-{case}-{case}-1120-{y}a.csv"))
    return A.series(b["収支見通し"], "国庫（特別国庫）")


def wakareme(a, b, n):
    """現行 a と試算 b で損得が分かれる報酬比例の月額（万円、1人分・基礎年金が満額）。下がらなければ None"""
    sage = 1 - b["model_hirei"][n] / a["model_hirei"][n]
    return (b["model_kiso"][n] - a["model_kiso"][n]) / 2 / sage / 1e4 if sage > 1e-9 else None


def main():
    for case, name in CASES:
        R = {y: A.load_run(SUURI, case, y, y) for y in YOBI}
        print(f"\n## {name}\n")
        print("| 予備 | 所得代替率（比例／基礎） | 比例／基礎の終了 | 単身・平均賃金の代替率 | 国年2119末÷2120支出 | 国年積立金 2026末→2120末 兆円 | 厚年積立金 2026末／2060末 兆円 | 厚年2119末÷2120支出 |")
        print("|---|---|---|---|---|---|---|---|")
        for y in YOBI:
            r = R[y]; t, h, k = r["final_rr"]
            print(f"| {y} | {t:.1f}（{h:.1f}／{k:.1f}） | {r['hirei_end']}／{r['kiso_end']} | {h + k / 2:.1f} | {r['kn_dogai_2119']:.2f} | "
                  f"{r['kn_tumitate'][2026] / 1e12:.1f}→{r['kn_tumitate'][2120] / 1e12:.1f} | "
                  f"{r['kou_tumitate'][2026] / 1e4:.1f}／{r['kou_tumitate'][2060] / 1e4:.1f} | {r['kou_tumitate'][2119] / r['kou_out'][2120]:.2f} |")
        print("\n| 兆円・名目 | 年度 | 拠出金の合計 000／602／603 | 国庫（基礎＋特別） 000／602／604 | 厚年等の拠出金 000→604 | モデル年金 000→604 万円 |")
        print("|---|---|---|---|---|---|")
        tk = {y: tokubetu(case, y) for y in YOBI}
        for n in (2030, 2040, 2060, 2100):
            T = lambda y: R[y]["kyo_total"][n] / 1e12
            K = lambda y: (R[y]["kokko_total"][n] + tk[y][n]) / 1e12
            Q = lambda y: (R[y]["kyo_total"][n] - R[y]["kn_kyoshutu"][n]) / 1e12
            print(f"| | {n} | {T('000'):.1f}／{T('602'):.1f}／{T('603'):.1f} | {K('000'):.1f}／{K('602'):.1f}／{K('604'):.1f} | {Q('000'):.1f}→{Q('604'):.1f} | "
                  f"{R['000']['model_total'][n] / 1e4:.1f}（{R['000']['model_kiso'][n] / 1e4:.1f}／{R['000']['model_hirei'][n] / 1e4:.1f}）→{R['604']['model_total'][n] / 1e4:.1f}（{R['604']['model_kiso'][n] / 1e4:.1f}／{R['604']['model_hirei'][n] / 1e4:.1f}） |")
        w = {n: wakareme(R["000"], R["604"], n) for n in range(2027, 2121)}
        lo = min((n for n in w if w[n] is not None), key=w.get, default=None)
        print("\n損得が分かれる報酬比例の月額（万円）：" + ("報酬比例が下がらないので、なし" if lo is None else
              "、".join(f"{n}年度 {w[n]:.1f}" for n in (2040, 2060) if w[n]) + f"、最も低い{lo}年度 {w[lo]:.1f}")
              + "。平均賃金で40年の人の報酬比例は " + "、".join(f"{n}年度 {R['000']['model_hirei'][n] / 1e4:.1f}" for n in (2027, 2040, 2060)))
        # 検算：移管は2つの勘定の間の移動なので、2026年度末の合計は変わらない
        a = R["603"]["kn_tumitate"][2026] + R["603"]["kou_tumitate"][2026] * 1e8
        b = R["604"]["kn_tumitate"][2026] + R["604"]["kou_tumitate"][2026] * 1e8
        print(f"\n検算 2026年度末の国年＋厚年：603 {a / 1e12:.6f} 兆円 / 604 {b / 1e12:.6f} 兆円（差 {b - a:.0f} 円）。移管前の国年 {R['603']['kn_tumitate'][2026] / 1e12:.2f}、2120年度末 602 {R['602']['kn_tumitate'][2120] / 1e12:.0f}・603 {R['603']['kn_tumitate'][2120] / 1e12:.0f} 兆円、最小の国年 {min(v for q, v in R['604']['kn_tumitate'].items() if q >= 2026 and q < 2120) / 1e12:.2f} 兆円")


if __name__ == "__main__":
    main()
