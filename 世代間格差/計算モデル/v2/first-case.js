'use strict';
// 1950年4月2日生まれの民間会社員、20歳加入・60歳退職。金額は名目、労使折半前の料率。
const fs = require('node:fs');
const path = require('node:path');
const source = require('../../データ/v2/公表値.json');

const {monthlyWages} = require('./earnings.js');
const {cpi} = require('../../データ/v1/inputs.json');
const monthly = monthlyWages();

function at(table, month) {
  const key = Object.keys(table).map(Number).filter(k => k <= month).at(-1);
  if (key === undefined) throw new Error('資料の範囲外 ' + month);
  return table[key];
}

const {firstPayment, schedule} = require('./eligibility.js');
function maleStart(birth) {
  const {proportional, regular} = schedule(birth,'m');
  return proportional?.start ?? regular;
}

function ledger() {
  const rows = [];
  const birth = '1950-04-02';
  const {proportional, regular} = schedule(birth,'m');
  for (let i = 0; ; i++) {
    const calendar = 3 + i;
    const year = 1970 + Math.floor(calendar / 12);
    const month = calendar % 12 + 1;
    const ym = year * 100 + month, fy = month < 4 ? year - 1 : year;
    if (ym > regular) break;
    const covered = i < 480;
    const phase = covered ? '加入' : ym < proportional.start ? '待機' : ym < regular ? '特別支給（報酬比例）' : '老齢基礎・厚生へ切替';
    const rate = covered ? at(source.perMille, ym)[0] : null;
    // 第1版と同じ男女計の比較用賃金。2003年度から賞与込みの月額換算。
    const wage = covered ? (fy < 2003 ? monthly : source.total)[fy] : null;
    if (covered && !(wage > 0)) throw new Error('報酬の欠落 ' + fy);
    const type = !covered ? '' : fy >= 2003 ? '総報酬月額換算' :
      source.monthly[fy] ? '年度末平均' : fy <= 1975 ? '年度末平均（年報）' : '年度末平均（復元）';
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
// 加入中に全額納付した場合。死亡確率・割引率を掛けず、価格換算は各月で行う。
function premiums(rows) {
  const paid = rows.filter(r => r.phase === '加入');
  if (paid.length !== 480) throw new Error('加入月数が480か月と一致しない');
  const years = new Map();
  for (const [i,r] of paid.entries()) {
    const ym = (1970 + Math.floor((i+3)/12))*100 + (i+3)%12 + 1;
    if (r.ym !== ym || r.fy !== 1970 + Math.floor(i/12) || !(cpi[ym]>0) ||
        !(r.employee>0 && r.employer>0)) throw new Error('不完全な月別台帳 ' + ym);
    if (!years.has(r.fy)) years.set(r.fy, {fy:r.fy, own:0, firm:0, ownReal:0, firmReal:0});
    const y = years.get(r.fy);
    y.own += r.employee;
    y.firm += r.employer;
    y.ownReal += r.employee * 112.3 / cpi[ym];
    y.firmReal += r.employer * 112.3 / cpi[ym];
  }
  const result = [...years.values()];
  const sum = {fy:'合計', own:0, firm:0, ownReal:0, firmReal:0};
  for (const y of result) for (const key of ['own','firm','ownReal','firmReal']) sum[key]+=y[key];
  return [...result,sum];
}
function annualCsv(rows) {
  const header = '年度,本人名目円,会社名目円,労使名目円,本人2025年度価格円,会社2025年度価格円,労使2025年度価格円';
  const lines = premiums(rows).map(({fy,own,firm,ownReal,firmReal}) =>
    [fy,...[own,firm,own+firm,ownReal,firmReal,ownReal+firmReal].map(v=>v.toFixed(5))].join(','));
  return '\ufeff' + [header,...lines].join('\n') + '\n';
}
if (require.main === module) {
  const output = path.resolve(__dirname, '../../計算結果/v2');
  fs.mkdirSync(output, {recursive:true});
  const rows = ledger();
  const annual = annualCsv(rows);
  fs.writeFileSync(path.join(output, '1950年男性_月別照合.csv'), csv(rows));
  fs.writeFileSync(path.join(output, '1950年男性_年度別保険料.csv'), annual);
}
module.exports = {ledger, csv, premiums, annualCsv, maleStart, firstPayment, at};
