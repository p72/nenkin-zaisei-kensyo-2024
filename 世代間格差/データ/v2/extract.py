"""独立照合用データを標準出力に書く。Python 3、lxml、curl、pdftotext が必要。"""
from pathlib import Path
import json
import re
import subprocess
import tempfile
from lxml import html

sources = {
    '厚生年金保険料率': 'https://www.nenkin.go.jp/service/kounen/hokenryo/ryogaku/20140710.files/kouseinennkinnhokennryourituhyou.pdf',
    '国民年金保険料': 'https://www.nenkin.go.jp/service/kokunen/hokenryo/hensen.html',
    '標準報酬月額': 'https://www.mhlw.go.jp/topics/nenkin/zaisei/zaisei/report/pdf/all.pdf#page=47',
    '総報酬月額換算': 'https://www.mhlw.go.jp/content/12501000/001313778.pdf#page=12',
    '老齢基礎年金': 'https://www.nenkin.go.jp/service/jukyu/seido/roureinenkin/jukyu-yoken/20150401-02.html',
}


def pdf(path, page):
    return subprocess.check_output(['pdftotext', '-layout', '-f', str(page),
                                    '-l', str(page), str(path), '-'], encoding='utf8')


def extract(files):
    rates = {}
    previous = [None, None]
    for line in pdf(files['厚生年金保険料率'], 1).splitlines():
        match = re.match(r'^\s*([昭平])\s*(\d+)\.\s*(\d+)\.\s*1～\s+(\S+)\s+(\S+)', line)
        if not match:
            continue
        era, year, month, male, female = match.groups()
        date = ({'昭': 1925, '平': 1988}[era] + int(year)) * 100 + int(month)
        if not 196911 <= date <= 201709 or male == female == '↓':
            continue
        rates[date] = [previous[i] if v == '↓' else float(v) for i, v in enumerate((male, female))]
        previous = rates[date]
    assert len(rates) == 36 and all(all(r) for r in rates.values())
    assert rates[196911] == [62, 46] and rates[201709] == [183, 183]

    national = {}
    tree = html.fromstring(files['国民年金保険料'].read_text(encoding='utf8'))
    for tr in tree.xpath('//tr[th and td]'):
        m = re.match(r'(昭和|平成|令和)\s*(元|\d+)年\s*(\d+)月', tr.find('th').text_content().strip())
        if not m:
            continue
        year = {'昭和': 1925, '平成': 1988, '令和': 2018}[m[1]] + int(m[2].replace('元', '1'))
        date = year * 100 + int(m[3])
        if date <= 202604:
            # 1970年6月までの年齢別料率は第1版の全対象者が35歳未満。
            national[date] = int(re.search(r'￥([\d,]+)', ' '.join(tr.find('td').itertext()))[1].replace(',', ''))
    assert national[196104] == 100 and national[202604] == 17920

    monthly = {}
    for y, amount in re.findall(r'\((\d{4})\)\s+([\d,]+)', pdf(files['標準報酬月額'], 47)):
        if 1970 <= int(y) <= 2002:
            monthly[int(y)] = int(amount.replace(',', ''))
    total = {}
    # 同じページの下段（男性）は男女計に混ぜない。
    totals_page = pdf(files['総報酬月額換算'], 12).split('注１')[0]
    for y, amount in re.findall(r'\((\d{4})\)\s+[\d,]+\s+[\d,]+\s+(?:・|[\d,]+)\s+([\d,]+)', totals_page):
        if 2003 <= int(y) <= 2018:
            total[int(y)] = int(amount.replace(',', ''))
    assert len(monthly) == 26 and len(total) == 16 and total[2003] == 375064
    text = files['老齢基礎年金'].read_text(encoding='utf8')
    if not all(value in text for value in ['847,300円', '844,900円', '令和8年']):
        raise ValueError('令和8年度の資料が更新された可能性あり。保存値との比較が必要。')
    return dict(sources=sources, perMille=rates, national=national,
                monthly=monthly, total=total, basic2026=[844900, 847300])


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        files = {label: Path(tmp) / label for label in sources}
        for name, url in sources.items():
            subprocess.run(['curl', '-fsSL', '--retry', '2', url.split('#')[0],
                            '-o', str(files[name])], check=True)
        print(json.dumps(extract(files), ensure_ascii=False, indent=2))
