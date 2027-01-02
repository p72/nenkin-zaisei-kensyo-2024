'use strict';
// 1950年4月2日生まれの民間会社員、20歳加入・60歳退職。金額は名目、労使折半前の料率。
const fs = require('node:fs');
const path = require('node:path');
const source = require('../../データ/v2/公表値.json');

function at(table, month) {
  const key = Object.keys(table).map(Number).filter(k => k <= month).at(-1);
  if (key === undefined) throw new Error('資料の範囲外 ' + month);
  return table[key];
}

// 一般男子の報酬比例部分。特例・在職停止なし。定額部分はこの事例の対象外。
function firstPayment(birth, age) {
  const d = new Date(birth + 'T00:00:00Z');
  if (!Number.isFinite(+d) || d.toISOString().slice(0,10) !== birth) throw new RangeError(birth);
  d.setUTCFullYear(d.getUTCFullYear() + age);
  d.setUTCDate(d.getUTCDate() - 1); // 到達日は誕生日の前日
  d.setUTCDate(1);
  d.setUTCMonth(d.getUTCMonth() + 1);
  return d.getUTCFullYear() * 100 + d.getUTCMonth() + 1;
}
function maleStart(birth) {
  const age = 60 + ['1953','1955','1957','1959','1961'].filter(y => birth >= y + '-04-02').length;
  return firstPayment(birth, age);
}

function ledger() {
  const rows = [];
  const birth = '1950-04-02';
  const special = maleStart(birth), regular = firstPayment(birth, 65);
  for (let i = 0; ; i++) {
    const calendar = 3 + i;
    const year = 1970 + Math.floor(calendar / 12);
    const month = calendar % 12 + 1;
    const ym = year * 100 + month, fy = month < 4 ? year - 1 : year;
    if (ym > regular) break;
    const covered = i < 480;
    const phase = covered ? '加入' : ym < special ? '待機' : ym < regular ? '特別支給（報酬比例）' : '老齢基礎・厚生へ切替';
    const rate = covered ? at(source.perMille, ym)[0] : null;
    // 第1版と同じ男女計の比較用賃金。2003年度から賞与込みの月額換算。
    const wage = covered ? (fy < 2003 ? source.monthly : source.total)[fy] ?? null : null;
    const type = !covered ? '' : wage === null ? '資料未収録' : fy < 2003 ? '年度末平均' : '総報酬月額換算';
    // 1995〜2002年度は6・12月に各1か月分の賞与を仮定。100円未満を切り捨てて1%。
    const bonus = ym >= 199504 && ym < 200304 && [6,12].includes(month);
    const extra = wage === null ? null : bonus ? Math.floor(wage / 100) : 0;
    // 料率は千分率で小数第2位まで。給与控除の端数処理前に各側の金額を算出。
    const half = wage === null ? null : (wage * Math.round(rate * 100) + extra * 100000) / 200000;
    rows.push({ym,fy,phase,rate,type,wage,extra,employee:half,employer:half});
  }
  return rows;
}
function csv(rows) {
  const header = '対象年月,年度,区分,労使料率合計（千分率）,報酬の基準,報酬月額（円）,仮定賞与の特別保険料合計（円）,本人保険料試算（円）,会社保険料試算（円）';
  return '\ufeff' + [header, ...rows.map(r => Object.values(r).join(','))].join('\n') + '\n';
}
if (require.main === module) {
  const output = path.resolve(__dirname, '../../計算結果/v2');
  fs.mkdirSync(output, {recursive:true});
  fs.writeFileSync(path.join(output, '1950年男性_月別照合.csv'), csv(ledger()));
}
module.exports = {ledger, csv, maleStart, firstPayment, at};
