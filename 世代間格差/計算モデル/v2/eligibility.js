'use strict';
// 一般の民間被用者。必要な加入期間等を満たし、支給停止・特例がない場合。
// 日付は暦日、年月は支給対象月。振込月への換算はしない。
function firstPayment(birth, age) {
  const d = new Date(birth + 'T00:00:00Z');
  if (!Number.isFinite(+d) || d.toISOString().slice(0,10) !== birth) throw new RangeError(birth);
  d.setUTCFullYear(d.getUTCFullYear() + age);
  d.setUTCDate(d.getUTCDate() - 1); // 到達日は誕生日の前日。2月29日の平年は2月28日。
  d.setUTCDate(1);
  d.setUTCMonth(d.getUTCMonth() + 1);
  return d.getUTCFullYear() * 100 + d.getUTCMonth() + 1;
}

function schedule(birth, sex) {
  const regular = firstPayment(birth, 65);
  if (sex !== 'm' && sex !== 'f') throw new RangeError('性別はmまたはf');
  const offset = sex === 'f' ? 5 : 0;
  // 検証済みの移行表の範囲に限定。旧制度で女性が60歳前から受け取る場合は含めない。
  if (birth < (1940+offset)+'-04-02') throw new RangeError('検証対象より前の生年月日');
  const startAge = first => {
    let age = 60;
    while (age < 65 && birth >= (first + offset + 2*(age-60))+'-04-02') age++;
    return age;
  };
  function special(age) {
    if (age === 65) return null;
    const start = firstPayment(birth,age);
    const end = regular % 100 === 1 ? regular - 89 : regular - 1;
    return {start, end};
  }
  return {proportional:special(startAge(1953)), flat:special(startAge(1941)), regular};
}
module.exports = {firstPayment, schedule};
