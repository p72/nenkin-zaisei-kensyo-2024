'use strict';
function pensionModel(D) {
 const lookup=T=>{
   const keys=Object.keys(T).map(Number).sort((a,b)=>a-b);
   return t=>{let i=keys.length-1;while(i>=0&&keys[i]>t)i--; if(i<0)throw Error('missing '+t);return T[keys[i]]};
 };
 const np=lookup(D.premium),base=lookup(D.basic),rate=lookup(D.rates),rv=lookup(D.rev),old=lookup(D.old);
 const ym=(fy,j)=>100*(fy+Number(j>=9))+(j+3)%12+1;
 const cpi=t=>t<=202611?D.cpi[t]:116.2*1.008**((Math.floor(t/100)-2026)+(t%100-11)/12);
 const avg=y=>Array.from({length:12},(_,i)=>cpi(ym(y,i))).reduce((x,v)=>x+v)/12;
 const c26=avg(2026),c27=avg(2027);
 function ratio(y){
   if(y<=2026)return 1;if(y>=2057)return 25.5/36;
   let a=y,b=y;while(!D.slide[a])a--;while(!D.slide[b])b++;
   return (a===b?D.slide[a]:D.slide[a]+(D.slide[b]-D.slide[a])*(y-a)/(b-a))/36;
 }
 function irr(flow){
   let a=-.3,b=.5;
   for(let i=0;i<46;i++){
     const r=(a+b)/2,m=(1+r)**(-1/12);let v=0;
     for(let k=flow.length-1;k>=0;k--)v=v*m+flow[k];
     if(v>0)a=r;else b=r;
   }return (a+b)/2;
 }
 const first=(plan,sex)=>plan==='N'?1941:sex==='m'?1961:1966;
 const defaults={plan:'N',sex:'m',life:0,discount:.01,scenario:'slide',bonus:2,share:1};
 function simulate(b,opts={},detail=false){
   const p={...defaults,...opts},E=p.plan==='E',s=p.sex;
   if(!Number.isInteger(b)||b<first(p.plan,s)||b>2010)throw Error('対象外の生年');
   const W=p.scenario==='flat'?1:1.005, V=D.surv[s][b], weight=(i,j)=>p.life?+(i+20+j/12<=p.life):V[i]*(V[i+1]/V[i])**(j/12);
   const z={birth:b,own:0,employer:0,paid:0,basic:0,earn:0,benefit:0,pvPaid:0,pvBenefit:0,paidNom:0,benefitNom:0,pubPaid:0,pubBen:0,years:0,s65:p.life?1:V[45],feeFull:0,nomFull:0,nomPast:0,realPast:0,benPast:0};
   const flow=[],monthly=[],annual=[]; let A=0,B=0;
   for(let age=20;age<(p.life?p.life+1:120);age++){
     const y=b+age,f=y>2026?avg(y)/c26:1,g=W**Math.max(0,Math.min(y,b+67)-2026);
     const adj=(p.scenario==='slide'?ratio(y):1);
     const w=E&&age<60?(D.wage[y]??(D.wage[2025]*avg(y)/112.3*W**(y-2025))):0;
     let line={y,age,survival:weight(age-20,0),own:0,employer:0,paid:0,basic:0,earn:0,nomPaid:0,nomBenefit:0,pv:0};
     for(let j=0;j<12;j++){
       if(age===p.life&&j>0)break;
       const t=ym(y,j),C=cpi(t),def=112.3/C,i=age-20,k=12*i+j,disc=(1+p.discount)**(-k/12);
       const S=weight(i,j),payS=age<60?weight(i,j+1):0;
       let fee=0,ba=0,ep=0,pr=0,extra=0,rev=0,orv=0;
       if(age<60){
         if(!E)fee=y<=2027?np(t):18290*avg(y)/c27*W**(y-2027);
         else{
           const early=t<200304;pr=rate(t)[s==='m'?0:1]/1000;
           if(t>=199504&&early&&(t%100===6||t%100===12))extra=Math.floor(w*p.bonus/200)*100*.01;
           fee=w*pr+extra;
           const index=y>2026?f*W**(y-2026):1;
           rev=rv(t)/index;orv=old(t)/index;
           A+=w*rev*(early?.007125:.005481);
           B+=w*orv*(early?.0075:.005769)*1.082;
         }
       }else if(k>540){
         let h=base(t);if(Array.isArray(h))h=h[+(b>=1956)];
         ba=h/12*f*g*adj;
         if(E)ep=Math.max(A,B)/12*f*g;
         z.years+=S/12;
       }
       const own=fee*(E?.5:1),firm=fee-own,paid=own+p.share*firm;
       const x=paid*payS*def,u=ba*S*def,v=ep*S*def;
       z.own+=own*payS*def;z.employer+=firm*payS*def;z.paid+=x;z.basic+=u;z.earn+=v;
       z.pvPaid+=x*disc;z.pvBenefit+=(u+v)*disc;
       z.paidNom+=paid*payS;z.benefitNom+=(ba+ep)*S;
       z.feeFull+=paid*def;z.nomFull+=paid;
       if(t<=202612){z.nomPast+=paid;z.realPast+=paid*def}
       if(y<=(E?2025:2027))z.pubPaid+=x;
       if(y<=2026)z.pubBen+=u+v;
       flow.push(u+v-x);
       if(detail){
         line.own+=own*payS*def;line.employer+=firm*payS*def;line.paid+=x;line.basic+=u;line.earn+=v;
         line.nomPaid+=paid*payS;line.nomBenefit+=(ba+ep)*S;line.pv+=(u+v-x)*disc;
         monthly.push([t,y,age,S,payS,C,w,pr,extra,rev,orv,own,firm,ba,ep,x,u,v,(u+v-x)*disc]);
       }
     }
     if(detail)annual.push(line)
   }
   // Calendar history conditional on survival through Dec 2026, even for short hypothetical lives.
   for(let y=b+65;y<=2026;y++)for(let j=0;j<12;j++){
     const t=ym(y,j);if(t<=202612&&t>(b+65)*100+4){
       const h=base(t);z.benPast+=((Array.isArray(h)?h[+(b>=1956)]:h)+Math.max(A,B))/12;
     }
   }
   z.benefit=z.basic+z.earn;z.net=z.benefit-z.paid;z.npv=z.pvBenefit-z.pvPaid;
   z.mult=z.benefit/z.paid;z.pvMult=z.pvBenefit/z.pvPaid;z.irr=irr(flow);z.A=A;z.B=B;
   if(!Object.values(z).every(Number.isFinite))throw Error('計算不能 '+b);
   return detail?{z,annual,monthly,flow}:z;
 }
 return {simulate,first,defaults,ratio,cpi};
}
if(typeof module!=='undefined')module.exports=pensionModel;
