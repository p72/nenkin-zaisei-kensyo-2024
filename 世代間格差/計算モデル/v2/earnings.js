'use strict';
const assert = require('node:assert/strict');
const yearbooks = require('../../データ/v2/社会保障統計年報.json');
const published = require('../../データ/v2/公表値.json');

// 第2-2-4表は1975年度まで任意継続を除外。1976年度から第4種を含める。
// 年報の第101表で第1〜3種の総額を求め、最後にだけ円単位に丸める。
function reconstruct(year, input = yearbooks) {
  const {total, voluntary, voluntaryMean, otherMean, counts} = input.distributions[year];
  const grades = year === 1980 ? input.grades1980 : input.grades;
  assert.equal(counts.length, grades.length);
  const n = counts.slice();
  if (year === 1977) {
    // 昭和54年版・20万円等級の「計」は種別内訳の合算より50人少ない。
    const {wage, printed, parts} = input.check1977;
    const i = grades.indexOf(wage);
    assert.equal(n[i], printed);
    n[i] = parts.reduce((a,b) => a+b, 0);
    assert.equal(n[i] - printed, 50);
  }
  assert.equal(n.reduce((a,b) => a+b, 0) + voluntary, total, year+'年度の人数');
  const gross = n.reduce((s,count,i) => s + count * grades[i], 0);
  assert.equal(Math.round(gross / (total - voluntary)), otherMean, year+'年度の第1〜3種平均');
  const combined = gross + voluntary * voluntaryMean;
  // 第4種の平均が円未満を丸めていても、復元結果は変わらないことを確認。
  const wage = Math.round(combined / total);
  for (const delta of [-1,1]) assert.equal(Math.round((combined+delta*voluntary)/total), wage);
  return wage;
}

function monthlyWages() {
  const monthly = {...published.monthly};
  function add(fy, amount) {
    if (Object.hasOwn(monthly,fy)) assert.equal(monthly[fy], amount, fy+'年度の重複照合');
    else monthly[fy] = amount;
  }
  for (const [fy,amount] of Object.entries(yearbooks.excludingVoluntary)) add(fy,amount);
  for (let fy=1976;fy<=1980;fy++) add(fy,reconstruct(fy));
  return monthly;
}
module.exports = {reconstruct, monthlyWages};
