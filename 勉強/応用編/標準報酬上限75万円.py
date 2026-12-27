#!/usr/bin/env python3
"""標準報酬月額の上限75万円に効果はあるか：「ケース3901」の経済前提の復元版と、記事の数字との照合（非公式）。

記事の計算（2026-11-05）で使った経済前提ファイルは残っていない。これは**元のファイルそのものではなく**、
記事の表に書かれた数字から作り直した復元版である。

  もとにするもの  econ-3002.csv（成長型経済移行・継続、公式）。2024年度までは手を付けない
  2025〜2028年度  記事の表の物価・実質賃金・実質運用利回り
  2029年度以降    物価2.0%・実質賃金1.5%・実質運用利回り3.2%で一定
                  （公式の3002は2033年度まで賃金0.8〜0.9%・利回り2.8%。そこは記事の表に合わせて置き換える）

試算番号は 3902 にする。3901 は 標準報酬別の損得.py が別の前提（独自の前提A）で使っているため。

使い方（リポジトリの直下で）
  python3 勉強/応用編/標準報酬上限75万円.py econ                       # econ-3902.csv を作る
  検証/実行/run_pipeline.sh 3902 1 1 0 2                               # 基本ケース（労働参加漸進）
  python3 勉強/応用編/標準報酬上限75万円.py check kihon                # 記事の基本ケースと照合
  HOUJOU=1 STEPS=25 SKIP_BUILD=1 検証/実行/run_pipeline.sh 3902 1 1 0 2  # 上限75万円（基礎年金は据え置き）
  python3 勉強/応用編/標準報酬上限75万円.py check 75                   # 記事の上限75万円と照合
  （2回目の計算は1回目の出力を上書きするので、この順に照合する）
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PREFIX = os.environ.get("SUURI_PREFIX", os.path.join(ROOT, "work"))
EMP = os.path.join(PREFIX, "suuri", "rev2024", "emp")
MOTO = os.path.join(ROOT, "papers", "001365945", "データ", "suuri", "rev2024", "emp", "data", "u-rev", "econ", "econ-3002.csv")
BANGO = "3902"
# 年度: (実質運用利回り, 実質賃金上昇率, 物価上昇率)。記事の表のとおり
IKO = {25: ("3.6", "0.6", "3.0"), 26: ("3.6", "0.9", "2.7"), 27: ("3.4", "1.1", "2.4"), 28: ("3.4", "1.3", "2.2")}
CHOKI = ("3.2", "1.5", "2")
# 記事の数字（表示の桁まで）
KIJI = {
    "kihon": {"所得代替率": 55.60, "うち基礎": 30.63, "うち比例": 24.97, "比例の調整終了年度": 2024, "基礎の調整終了年度": 2042,
              "積立度合（2050年度）": 9.73, "積立金（2050年度、2024年度の物価、兆円）": 676},
    "75": {"所得代替率": 55.60, "うち基礎": 30.63, "うち比例": 24.97, "比例の調整終了年度": 2024, "基礎の調整終了年度": 2042,
           "積立度合（2050年度）": 9.97, "積立金（2050年度、2024年度の物価、兆円）": 694},
}


def econ():
    out = []
    for line in open(MOTO):
        f = line.rstrip("\n").split(",")
        if f[0] and int(f[0]) >= 25:
            r, w, p = IKO.get(int(f[0]), CHOKI)
            f[1:7] = [r, r, w, w, w, p]
        out.append(",".join(f))
    d = os.path.join(EMP, "data", "u-rev", "econ")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"econ-{BANGO}.csv")
    with open(p, "w") as fp:
        fp.write("\n".join(out) + "\n")
    print("書き出し:", p)


def _hyo(path, midashi, nendo):
    """見出し行のあとの最初の表から、その年度の行を {列名: 値} で返す（同じ列名は先のものを取る）。"""
    L = open(path).read().split("\n")
    i = next(k for k, l in enumerate(L) if midashi in l)
    h = next(k for k in range(i, len(L)) if L[k].strip().startswith("年度"))
    r = next(l for l in L[h + 1:] if l.split(",")[0].strip() == str(nendo))
    out = {}
    for a, b in zip(L[h].split(","), r.split(",")):
        out.setdefault(a.strip(), b.strip())
    return out


def check(which):
    b = os.path.join(EMP, "rslt", "ez_arev", "shushi")
    n = "-".join([BANGO] * 4) + "-1120-000"
    sm, sh = os.path.join(b, f"03summary.{n}_08sum.csv"), os.path.join(b, f"01shushi.{n}e_08tou.csv")
    e, s = _hyo(sm, "経済前提等", 50), _hyo(sh, "スライド調整後】", 50)
    last = _hyo(sm, "経済前提等", 120)
    end = next(l for l in open(sm).read().split("\n") if l.startswith("終了年度")).split(",")
    defl = float(e["モデル年金額"]) / float(e["モデル年金額（物価割り戻し）"])
    got = {"所得代替率": float(last["所得代替率"]), "うち比例": float(_hiritsu(last, 1)), "うち基礎": float(_hiritsu(last, 2)),
           "比例の調整終了年度": 2000 + int(end[2]), "基礎の調整終了年度": 2000 + int(end[5]),
           "積立度合（2050年度）": float(s["積立度合"]), "積立金（2050年度、2024年度の物価、兆円）": float(s["年度末積立金"]) / 1e4 / defl}
    ok = True
    for k, v in KIJI[which].items():
        hit = round(got[k], 2 if isinstance(v, float) else 0) == v
        ok &= hit
        print(f"{'一致  ' if hit else '不一致'} {k}: 記事 {v} / 復元版 {got[k]:.4f}")
    return 0 if ok else 1


def _hiritsu(row, i):
    """「うち比例」「うち基礎」は年金額と所得代替率の両方にある。所得代替率の側（率）を年金額の割合から出す。"""
    k = "うち比例" if i == 1 else "うち基礎"
    return float(row["所得代替率"]) * float(row[k]) / float(row["モデル年金額"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["econ"]:
        econ()
    elif len(a) == 2 and a[0] == "check" and a[1] in KIJI:
        sys.exit(check(a[1]))
    else:
        sys.exit(__doc__)
