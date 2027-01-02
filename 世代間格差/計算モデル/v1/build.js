const fs=require('node:fs'), path=require('node:path');
const root=path.resolve(__dirname,'../..');
const data=path.join(root,'データ/v1'), results=path.join(root,'計算結果/v1');
const simulator=path.join(root,'シミュレーター');
const D=require(path.join(data,'inputs.json')), m=require('./model.js')(D);
for(const dir of [results,simulator]) fs.mkdirSync(dir,{recursive:true});
const fields='生年 本人保険料実質 会社保険料実質 計上保険料実質 基礎実質 比例実質 給付実質 保険料PV 給付PV 計上保険料名目 給付名目 公表ベース保険料実質 公表ベース給付実質 受給年数 65歳生存率 480月納付実質 480月納付名目 生存時202612まで名目 生存時202612まで実質 生存時202612まで給付名目 実質収支 純現在価値 給付倍率 割引後倍率 実質IRR 本来年額2026換算 従前年額2026換算'.split(' ');
const monthfields='年月 年度 年齢 月初生存率 保険料算入確率 CPI 報酬月額または総報酬月換算 厚生料率 旧賞与特別保険料 再評価率2026換算 従前率2026換算 生存時本人名目 生存時会社名目 生存時基礎名目 生存時比例名目 計上保険料実質 基礎実質 比例実質 月次純現在価値'.split(' ');
const read=f=>fs.readFileSync(path.resolve(__dirname,f),'utf8');
const page=read('template.html').replace('__DATA__',()=>read(path.join(data,'inputs.json'))).replace('__REF__',()=>read(path.join(data,'sources.json'))).replace('__MODEL__',()=>read('model.js')).replace('__UI__',()=>'const fields='+JSON.stringify(fields)+',monthfields='+JSON.stringify(monthfields)+';\n'+read('ui.js'));
let rows=[['制度','性別','シナリオ','寿命','実質割引率','会社負担算入割合',...fields]],ann=[['制度','性別','生年','年度','年齢','年度初生存率','本人実質','会社実質','計上保険料実質','基礎実質','比例実質','保険料名目','給付名目','純現在価値']];
for(let plan of ['N','E'])for(let sex of ['m','f'])for(let b=m.first(plan,sex);b<=2010;b++){
 for(let [scenario,life,share] of [['slide',0,1],['flat',0,1],['wage',0,1],['slide',85,1],...(plan==='E'?[['slide',0,0]]:[])]){
  const det=m.simulate(b,{plan,sex,scenario,life,share},true),z=det.z;
  if(fields.length!==Object.keys(z).length||monthfields.length!==det.monthly[0].length)throw Error('不整合');
  rows.push([plan,sex,scenario,life||'生存確率',.01,share,...Object.values(z)]);
  if(scenario==='slide'&&!life&&share)for(let r of det.annual)ann.push([plan,sex,b,...Object.values(r)])
 }
}
for(let [name,list] of [['cohorts',rows],['annual',ann]])fs.writeFileSync(path.join(results,name+'.csv'),'\ufeff'+list.map(r=>r.join(',')).join('\r\n'));
console.log(rows.length-1,ann.length-1);
// Static fallback for viewers with scripting disabled.
const num=x=>Math.round(x/1e4).toLocaleString('ja-JP');
let backup='<noscript><style>#controls,#details,#controls+section,#controls+section+section,main>details:first-of-type,main>details:last-of-type{display:none}</style><section><h2>初期条件の集計表</h2><p>条件の変更と月別の確認には、このファイルをJavaScriptが有効なブラウザで開いてください。以下は男性・女性別の生存確率を反映した20歳時点の期待額です。実質賃金年＋0.5%、基礎年金の調整あり。会社員は労使合計です。税負担と障害・遺族給付は含みません。</p>';
for(let plan of ['N','E'])for(let sex of ['m','f']){
 backup+='<h3>'+(plan==='N'?'国民年金':'厚生年金')+'　'+(sex==='m'?'男性':'女性')+'（万円）</h3><div class="wrap"><table><thead><tr><th>生年</th><th>保険料</th><th>老齢給付</th><th>実質IRR</th></tr></thead><tbody>';
 for(let b=m.first(plan,sex);b<=2010;b++){
  const z=m.simulate(b,{plan,sex});backup+='<tr><td>'+b+'</td><td>'+num(z.paid)+'</td><td>'+num(z.benefit)+'</td><td>'+(100*z.irr).toFixed(2)+'%</td></tr>'
 }
 backup+='</tbody></table></div>'
}
backup+='</section><details><summary>データ出典</summary><ol>'+require(path.join(data,'sources.json')).map(([n,u])=>'<li><a href="'+u+'">'+n+'</a></li>').join('')+'</ol></details></noscript>';
fs.writeFileSync(path.join(simulator,'v1.html'),page.replace('<section id="controls">',()=>backup+'<section id="controls">'));
