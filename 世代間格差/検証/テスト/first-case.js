'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ref = require('../../データ/v2/公表値.json');
const data = require('../../データ/v1/inputs.json');
const v1 = require('../../計算モデル/v1/model.js')(data);
const {ledger, csv, premiums, annualCsv, maleStart, firstPayment, at} = require('../../計算モデル/v2/first-case.js');

// 第1版の月別出力を、別に取り直した原資料と突き合わせる。
const months = (birth, plan, sex='m') => v1.simulate(birth, {plan,sex},true).monthly;
const all = (first,plan,sex) => months(first,plan,sex).concat(months(first+40,plan,sex))
  .filter(r => r[2] < 60 && r[0] <= 202612);
const national = all(1941,'N','m');
assert.equal(national.length,789);
for (const r of national) assert.equal(r[11],at(ref.national,r[0]),String(r[0]));
for (const [birth,sex,count,index] of [[1961,'m',549,0],[1966,'f',489,1]]) {
  const rows = all(birth,'E',sex);
  assert.equal(rows.length,count);
  for (const r of rows) assert.equal(r[7],at(ref.perMille,r[0])[index]/1000,String(r[0]));
}
for (let fy=1981; fy<=2018; fy++)
  assert.equal(data.wage[fy],(fy < 2003 ? ref.monthly : ref.total)[fy],String(fy));
for (const [year,idx] of [[1950,0],[1961,1]]) {
  const schedule = months(year,'N');
  assert.equal(schedule.find(r=>r[13]>0)[0],firstPayment(year+'-04-02',65));
  assert.equal(schedule.find(r=>r[0]===202605)[13]*12,ref.basic2026[idx]);
}
assert.equal(months(1950,'N').filter(r=>r[2]<60).reduce((s,r)=>s+r[11],0),3904590);
assert.equal(months(1961,'E').find(r=>r[0]===199506)[8],3075);
console.log('第1版の公表資料照合 OK（国民789月、厚生男549月・女489月、報酬38年度、基礎年金2区分）');

for (const [year,before,after] of [[1953,201304,201405],[1955,201604,201705],
    [1957,201904,202005],[1959,202204,202305],[1961,202504,202605]]) {
  assert.equal(maleStart(year+'-04-01'),before);
  assert.equal(maleStart(year+'-04-02'),after);
}
const rows = ledger(), by = ym => rows.find(r=>r.ym===ym);
const fees = rows.filter(r=>r.phase==='加入'), special = rows.filter(r=>r.phase.startsWith('特別'));
assert.deepEqual([fees.length,fees[0].ym,fees.at(-1).ym],[480,197004,201003]);
assert.deepEqual([special.length,special[0].ym,special.at(-1).ym],[60,201005,201504]);
assert.equal(by(201004).phase,'待機');
assert.equal(rows.at(-1).ym,201505);
assert.equal(rows.at(-1).phase,'老齢基礎・厚生へ切替');
assert.equal(new Set(rows.map(r=>r.ym)).size,542);
for (const [ym,rate] of [[197004,62],[197110,62],[197111,64],[197311,76],[197608,91],
    [198010,106],[200303,173.5],[200304,135.8],[201003,157.04]]) assert.equal(by(ym).rate,rate);
const {reconstruct, monthlyWages} = require('../../計算モデル/v2/earnings.js');
const yearbooks = require('../../データ/v2/社会保障統計年報.json');
const restored = {1971:64301,1972:72081,1974:111268,1976:142790,1977:155250,1978:163821,1979:173022};
assert.equal(reconstruct(1980),ref.monthly[1980]);
const wages = monthlyWages();
for (const [fy,w] of Object.entries(restored)) {
  const subset = fees.filter(r=>String(r.fy)===fy);
  assert.equal(subset.length,12);
  assert.equal(wages[fy],w);
  assert(subset.every(r=>r.wage===w));
}
// 1977年度は「計」をそのまま使い、分母も等級別人数の合算に変える場合と比較。
const original = yearbooks.distributions[1977];
const gross = original.counts.reduce((s,n,i)=>s+n*yearbooks.grades[i],0);
const count = original.counts.reduce((s,n)=>s+n,0);
assert.equal(count+original.voluntary, original.total-50);
assert.equal(Math.round((gross+original.voluntary*original.voluntaryMean)/(count+original.voluntary)), restored[1977]);
const broken = structuredClone(yearbooks);
broken.distributions[1978].counts[0]++;
assert.throws(()=>reconstruct(1978,broken),/人数/);
assert.equal(fees.filter(r=>r.type==='年度末平均（年報）').length,36);
assert.equal(fees.filter(r=>r.type==='年度末平均（復元）').length,48);
assert(fees.every(r=>r.rate>0 && r.wage>0 && r.employee>0 && r.employee===r.employer));
assert(rows.slice(480).every(r=>r.wage===null && r.employee===null && r.employer===null));
assert.throws(()=>premiums(rows.slice(1)),/480/);
assert.throws(()=>premiums([{...rows[0],employee:null},...rows.slice(1)]),/不完全/);
assert.throws(()=>premiums([rows[1],...rows.slice(1)]),/不完全/);
const summary = premiums(rows);
assert.equal(summary.length,41);
const close = (a,b)=>assert(Math.abs(a-b)<0.00001, a+' vs '+b);
const last = summary.at(-1);
for (const side of ['own','firm']) {
  close(last[side],8264209.52295);
  close(last[side+'Real'],10494585.587974956);
}
close(fees.filter(r=>r.fy in restored).reduce((s,r)=>s+r.employee+r.employer,0),890042.414);
assert.equal(fees.reduce((s,r)=>s+r.extra,0),50372);
assert.equal(annualCsv(rows),fs.readFileSync(path.resolve(__dirname,'../../計算結果/v2/1950年男性_年度別保険料.csv'),'utf8'));
assert.equal(by(197004).employee,1698.986);
assert.equal(by(199506).extra,3075);
assert.equal(by(199506).employee,26908.725);
assert.equal(by(200306).extra,0);
assert.equal(by(200306).employee,25466.8456);
assert.equal(fees.filter(r=>r.extra>0).length,16);
assert.equal(csv(rows),fs.readFileSync(path.resolve(__dirname,'../../計算結果/v2/1950年男性_月別照合.csv'),'utf8'));
console.log('1950年男性の月別台帳 OK（加入480月、報酬あり480月、40年度の保険料、特別支給60月）');
