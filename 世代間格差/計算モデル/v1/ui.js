const M=pensionModel(D), $=id=>document.getElementById(id);
const fmt=(n,d=0)=>n.toLocaleString('ja-JP',{maximumFractionDigits:d,minimumFractionDigits:d}), man=n=>fmt(n/10000), pct=n=>fmt(100*n,2)+'%', times=n=>fmt(n,2)+'倍';
const tbl=(head,rows,ids=[])=>'<table><thead><tr>'+head.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+rows.map((r,i)=>'<tr class="'+(ids[i]===b?'hi':'')+'">'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
let p,b=1980,rows,detail;
$('refs').innerHTML=refs.map(([label,href])=>'<li><a target="_blank" rel="noopener" href="'+href+'">'+label+'</a></li>').join('');
for(let n=66;n<=105;n++)$('life').add(new Option(n+'歳で死亡',n));
function update(){
 p={plan:$('plan').value,sex:$('sex').value,life:+$('life').value,discount:+$('disc').value,scenario:$('scenario').value,share:+$('share').value,bonus:+$('bonus').value};
 let e=p.plan==='E',start=M.first(p.plan,p.sex);
 $('firm').hidden=$('bon').hidden=!e;
 if(!e){p.share=1;p.bonus=2}
 $('basis').textContent=(e?'会社員は民間の男女共通の平均報酬を適用。'+(p.share?'会社負担も含む。':'本人負担のみ。'):'自営業等で国民年金の定額保険料を納付。')+(p.life?'全員が'+p.life+'歳まで生存。':'20歳時点の1人当たり期待額。受給前の死亡も反映。')+'各年4月2日生まれ。';
 rows=[];for(let y=start;y<=2010;y++)rows.push(M.simulate(y,p));
 $('year').innerHTML=rows.map(z=>'<option value="'+z.birth+'">'+z.birth+'年生まれ</option>').join('');
 for(let id of ['from','to']){
   const prev=+$(id).value|| (id==='from'?1950:1990);
   $(id).innerHTML=$('year').innerHTML;$(id).value=Math.max(start,prev)
 }
 compare();pick(Math.max(b,start));
}
function compare(){
 const a=+$('from').value,c=+$('to').value;
 const x=rows.find(z=>z.birth===a),y=rows.find(z=>z.birth===c);
 const line=(t,k,fn=man)=>[t,fn(x[k]),fn(y[k]),fn(y[k]-x[k])];
 const u=M.simulate(a,{...p,life:85}),v=M.simulate(c,{...p,life:85});
 $('diff').innerHTML=tbl(['比較項目',a+'年',c+'年','差'],[
  line('生涯保険料（万円）','paid'),line('老齢給付（万円）','benefit'),line('給付－保険料（万円）','net'),line('純現在価値（万円）','npv'),
  ['実質IRR',pct(x.irr),pct(y.irr),fmt((y.irr-x.irr)*100,2)+'ポイント'],
  ['85歳固定の実質IRR',pct(u.irr),pct(v.irr),fmt((v.irr-u.irr)*100,2)+'ポイント']]);
 $('past').innerHTML=tbl(['生年','納付月数','保険料（円）','給付月数','老齢給付（円）'],rows.map(z=>[z.birth,Math.max(0,Math.min(480,(2026-z.birth-20)*12+9)),fmt(z.nomPast),Math.max(0,(2026-z.birth-65)*12+8),fmt(z.benPast)]));
}
$('from').onchange=$('to').onchange=compare;
function pick(y){
 b=y;$('year').value=b;detail=M.simulate(b,p,true);plot();summary();single()
}
function summary(){
 const list=rows.filter((z,i)=>$('each').checked||i===0||z.birth%10===0||z.birth===b);
 $('summary').innerHTML=tbl(['生年','保険料','老齢給付','倍率','実質IRR','純現在価値','割引後倍率'],list.map(z=>['<button data-b="'+z.birth+'">'+z.birth+'</button>',man(z.paid),man(z.benefit),times(z.mult),pct(z.irr),man(z.npv),times(z.pvMult)]),list.map(z=>z.birth))
}
$('summary').onclick=e=>{if(e.target.dataset.b){pick(+e.target.dataset.b);$('details').scrollIntoView({behavior:'smooth'})}};
function plot(){
 let key=$('metric').value,keys=key==='pair'?['paid','benefit']:[key],start=rows[0].birth;
 const W=Math.max(310,$('plot').clientWidth),H=228,L=W<470?53:73,R=W-23,T=22,F=190;
 const val=(z,k)=>k==='irr'?100*z[k]:k==='mult'?z[k]:z[k]/10000;
 const arr=rows.flatMap(z=>keys.map(k=>val(z,k)));
 let lo=Math.min(0,...arr),hi=Math.max(0,...arr),step=(hi-lo)/4||1;
 const X=t=>L+(R-L)*(t-start)/(2010-start),Y=v=>F-(v-lo)/(step*4)*(F-T);
 const label=(x,y,t,a='middle')=>'<text x="'+x+'" y="'+y+'" font-size="11" fill="#486272" text-anchor="'+a+'">'+t+'</text>';
 let svg='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="生年別の'+$('metric').selectedOptions[0].text+'">';
 for(let i=0;i<=4;i++){
   let v=lo+i*step;
   svg+='<path stroke="#dce5e7" d="M'+L+' '+Y(v)+' H'+R+'"/>'+label(L-7,Y(v)+4,fmt(v,key==='irr'||key==='mult'?2:0)+(key==='irr'?'%':key==='mult'?'倍':''),'end')
 }
 for(let y=start;y<=2010;y++)if(y===start||y===2010||y%10===0&&X(y)-L>35&&R-X(y)>35)svg+=label(X(y),211,y);
 svg+='<path d="M'+L+' '+Y(0)+' H'+R+'" stroke="#81929c"/><path d="M'+X(b)+' '+T+' V'+F+'" stroke="#83949d" stroke-dasharray="4 3"/>';
 keys.forEach((k,i)=>{
   let color=i?'#b46025':'#037a72';
   svg+='<path fill="none" stroke="'+color+'" stroke-width="2.7" d="M'+rows.map(z=>X(z.birth)+','+Y(val(z,k))).join(' L')+'"/>';
   svg+='<circle cx="'+X(b)+'" cy="'+Y(val(detail.z,k))+'" r="4.5" fill="'+color+'" stroke="white"/>';
 });
 $('plot').innerHTML=(key==='pair'?'<small style="color:#037a72">● 保険料</small>　<small style="color:#b46025">● 老齢給付</small>　<small>万円</small>':key==='npv'?'<small>万円</small>':'')+svg+'</svg><small>横軸は生年。グラフを押すとその年の値を表示します。</small>';
 $('plot').querySelector('svg').onclick=e=>{const r=e.currentTarget.getBoundingClientRect();pick(Math.max(start,Math.min(2010,Math.round(start+((e.clientX-r.left)*W/r.width-L)/(R-L)*(2010-start)))))};
 const z=detail.z;
 $('focus').innerHTML='<b>'+b+'年生まれ</b>　保険料 '+man(z.paid)+'万円　老齢給付 '+man(z.benefit)+'万円　実質IRR '+pct(z.irr)+'　純現在価値 '+man(z.npv)+'万円';
}
function single(){
 const z=detail.z,e=p.plan==='E';
 $('tiles').innerHTML=[['給付倍率',times(z.mult)],['65歳生存率',pct(z.s65)],['受給年数'+(p.life?'':'の期待値'),fmt(z.years,1)+'年'],['実質IRR',pct(z.irr)]].map(([a,c])=>'<div class="tile"><small>'+a+'</small><div class="num">'+c+'</div></div>').join('');
 $('single').innerHTML='<b>'+b+'年生まれ</b>　'+(b+20)+'年4月〜'+(b+60)+'年3月に加入し、'+(b+65)+'年5月分から受給。'+(e?'本人負担 '+man(z.own)+'万円、会社負担 '+man(z.employer)+'万円。老齢基礎年金 '+man(z.basic)+'万円、報酬比例 '+man(z.earn)+'万円。':'');
 $('split').innerHTML=tbl(['万円','公表額ベース','将来仮定分','合計','20歳時点の価値'],[['保険料',man(z.pubPaid),man(z.paid-z.pubPaid),man(z.paid),man(z.pvPaid)],['老齢給付',man(z.pubBen),man(z.benefit-z.pubBen),man(z.benefit),man(z.pvBenefit)],['給付－保険料','—','—',man(z.net),man(z.npv)]]);
 $('detailnote').innerHTML='公表額ベースの範囲は'+(e?'2025年度までの報酬統計を使った保険料推計（賞与等に仮定あり）':'2027年度までの公表保険料')+'と、2026年度までの年金額です。生存・物価に推計を含みます。<br>死亡を考慮せず480か月納めると、生涯保険料は実質'+man(z.feeFull)+'万円。うち2026年12月分までの名目額は'+fmt(z.nomPast)+'円'+(e?'（モデル推計）':'')+'です。';
 annual()
}
function annual(){
 const n=$('nom').checked;
 $('annual').innerHTML=tbl(['年度','年齢','年度初生存率',...(n?['保険料（円）','老齢給付（円）']:['保険料（円）','基礎（円）','報酬比例（円）']),'金額の根拠'],detail.annual.map(r=>[r.y,r.age,pct(r.survival),...(n?[fmt(r.nomPaid),fmt(r.nomBenefit)]:[fmt(r.paid),fmt(r.basic),fmt(r.earn)]),r.age<60?r.y<=(p.plan==='E'?2025:2027)?(p.plan==='E'?'平均報酬':'公表保険料'):'将来仮定':r.age<65?'待機':r.y<=2026?'公表年額から':'将来仮定']));
}
function save(name,data){
 const blob=new Blob(['\ufeff'+data.map(r=>r.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),a=document.createElement('a');
 a.href=URL.createObjectURL(blob);a.download=name+'.csv';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),20000)
}
const condition=()=>[p.plan,p.sex,p.life||'生存確率',p.discount,p.scenario,p.share,p.bonus];
const ch=['制度N国民E厚生','性別m男f女','死亡年齢','割引率','シナリオ','算入事業主割合','旧賞与月数'];
$('allcsv').onclick=()=>save('cohorts_'+p.plan+'_'+p.sex,[[...ch,...fields],...rows.map(z=>[...condition(),...Object.values(z)])]);
$('csv').onclick=()=>save('monthly_'+p.plan+'_'+p.sex+'_'+b,[[...ch,'生年',...monthfields],...detail.monthly.map(r=>[...condition(),b,...r])]);
$('year').onchange=()=>pick(+$('year').value);$('metric').onchange=plot;$('each').onchange=summary;$('nom').onchange=annual;
document.querySelectorAll('#controls select').forEach(el=>el.onchange=update);
$('reset').onclick=()=>{document.querySelectorAll('select').forEach(el=>el.selectedIndex=0);$('disc').value='0.01';$('from').value=$('to').value='';$('nom').checked=$('each').checked=false;b=1980;update()};
window.onresize=()=>plot();update();
