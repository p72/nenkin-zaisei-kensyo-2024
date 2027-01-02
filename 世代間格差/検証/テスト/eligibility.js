'use strict';
const assert = require('node:assert/strict');
const {schedule} = require('../../計算モデル/v2/eligibility.js');
// 厚労省「図3」と日本年金機構の移行図から、男女別の境界年・両側の支給開始年齢を転記。
// 最後の4列は報酬比例（前・後）、定額（前・後）。nullは当該部分の特別支給なし。
const boundaries = [
  [1941,1946, 60,60, 60,61], [1943,1948, 60,60, 61,62],
  [1945,1950, 60,60, 62,63], [1947,1952, 60,60, 63,64],
  [1949,1954, 60,60, 64,null],
  [1953,1958, 60,61, null,null], [1955,1960, 61,62, null,null],
  [1957,1962, 62,63, null,null], [1959,1964, 63,64, null,null],
  [1961,1966, 64,null, null,null],
];
for (const [male,female,p1,p2,f1,f2] of boundaries) {
  for (const [sex,year] of [['m',male],['f',female]]) {
    for (const [day,month,p,f] of [['01',4,p1,f1],['02',5,p2,f2]]) {
      const regular = (year+65)*100 + month;
      const band = age=>age===null ? null : {start:(year+age)*100+month,end:regular-1};
      assert.deepEqual(schedule(year+'-04-'+day,sex),{proportional:band(p),flat:band(f),regular});
    }
  }
}
assert.deepEqual(schedule('1950-04-02','m'),{proportional:{start:201005,end:201504},flat:null,regular:201505});
assert.deepEqual(schedule('1950-04-02','f'),{proportional:{start:201005,end:201504},flat:{start:201305,end:201504},regular:201505});
assert.deepEqual(schedule('1948-02-29','m').flat,{start:201203,end:201302});
assert.deepEqual(schedule('1950-01-01','m').proportional,{start:201001,end:201412});
assert.deepEqual(schedule('1950-12-31','m').proportional,{start:201101,end:201512});
assert.throws(()=>schedule('1950-02-29','m'),RangeError);
assert.throws(()=>schedule('1950-01-02','x'),RangeError);
assert.throws(()=>schedule('1940-04-01','m'),RangeError);
assert.throws(()=>schedule('1945-04-01','f'),RangeError);
console.log('特別支給の男女別の境界20組（40生年月日）、年越し、うるう年 OK');
