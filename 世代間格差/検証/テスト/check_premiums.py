"""月別・年度別CSVをJSの集計から独立に十進数で検算する。外部ライブラリ不要。"""
import csv
import json
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "計算結果/v2"
REF = json.loads((ROOT / "データ/v2/公表値.json").read_text(encoding="utf8"), parse_float=D)
CPI = json.loads((ROOT / "データ/v1/inputs.json").read_text(encoding="utf8"), parse_float=D)["cpi"]
WAGES = {
    **REF["monthly"], **REF["total"],
    "1971": 64301, "1972": 72081, "1974": 111268,
    "1976": 142790, "1977": 155250, "1978": 163821, "1979": 173022,
}


def read_rows(name):
    with (OUT / name).open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source)
        next(rows)
        return list(rows)


def check_annual(row, label, nominal, real):
    assert row[0] == str(label) and len(row) == 7
    expected = [nominal/2, nominal/2, nominal, real/2, real/2, real]
    for value, target in zip(row[1:], expected):
        assert abs(D(value)-target) <= D("0.0000051"), (label, value, target)


def main():
    monthly = read_rows("1950年男性_月別照合.csv")
    annual = read_rows("1950年男性_年度別保険料.csv")
    assert len(annual) == 41 and len(monthly) == 542
    assert sum(row[2] == "加入" for row in monthly) == 480
    total = total_real = D(0)
    for index, fy in enumerate(range(1970, 2010)):
        wage = WAGES[str(fy)]
        nominal = real = D(0)
        for n, month in enumerate([4,5,6,7,8,9,10,11,12,1,2,3]):
            t = f"{fy + (month < 4)}{month:02d}"
            change = max(k for k in REF["perMille"] if k <= t)
            rate = REF["perMille"][change][0]
            bonus = wage//100 if 1995 <= fy <= 2002 and month in (6,12) else 0
            both = rate*wage/1000 + bonus
            row = monthly[index*12+n]
            assert row[:3] == [t, str(fy), "加入"] and D(row[3]) == rate
            assert list(map(D, row[5:])) == [wage, bonus, both/2, both/2], t
            nominal += both
            real += both * D("112.3") / CPI[t]
        check_annual(annual[index], fy, nominal, real)
        total += nominal
        total_real += real
    check_annual(annual[-1], "合計", total, total_real)
    print(f"480か月・40年度の検算に合格。労使合計は名目{total:,.5f}円、2025年度価格{total_real:,.5f}円")


if __name__ == "__main__":
    main()
