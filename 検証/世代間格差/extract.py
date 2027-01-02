"""Python 3 + lxml + openpyxl, curl, pdftotext. Run from a clean source directory."""
import re,json,os,subprocess,unicodedata,openpyxl,csv,math
from lxml import html
from pathlib import Path
os.makedirs('data',exist_ok=True)
def src(f,url):
 p=Path('data')/f
 if not p.exists():subprocess.run(['curl','-fsSL','--retry','2',url,'-o',str(p)],check=True)
 return p
def pdf(f,url,a=1,b=1):
 p=src(f+'.pdf',url)
 return unicodedata.normalize('NFKC',subprocess.check_output(['pdftotext','-layout','-f',str(a),'-l',str(b),str(p),'-']).decode())
j='https://www.nenkin.go.jp/service/'
k='https://www.ipss.go.jp/'
h='https://www.mhlw.go.jp/'
def ym(x):
 a,b,c=re.match(r'(昭和|平成|令和)\s*(\d+|元)年\s*(\d+)月',x.strip()).groups()
 return (dict(昭和=1925,平成=1988,令和=2018)[a]+int(b.replace('元','1')))*100+int(c)
p=html.fromstring(src('pension',j+'kokunen/hokenryo/hensen.html').read_text())
premium={}
for tr in p.xpath('//tr[th and td]'):
 s=tr.xpath('./th')[0].text_content().strip()
 if re.match('^(昭和|平成|令和)',s):
  t=ym(s)
  if t<=202604:premium[t]=int(re.search('￥([0-9,]+)',tr.xpath('./td')[0].text_content().split('35歳以上')[0])[1].replace(',',''))
assert premium[196104]==100 and premium[202604]==17920
premium[202704]=18290
# Full-year entitlement in JPY, April 2 birth, prior and later birth groups from FY2023.
basic={200604:792100,201104:788900,201204:786500,201310:778500,201404:772800,201504:780100,201704:779300,201904:780100,202004:781700,202104:780900,202204:777800,202304:[792600,795000],202404:[813700,816000],202504:[829300,831700],202604:[844900,847300]}
def cpi(n):
 url='https://www.e-stat.go.jp/stat-search/file-download?statInfId=0000321038'+str(n)+'&fileKind=1'
 return {int(x[0]):float(x[1]) for x in csv.reader(src('c'+str(n),url).read_text(encoding='cp932').splitlines()) if x and x[0].isdigit() and x[1] and 196104<=int(x[0])<=202611}
cp=cpi(42); cp0=cpi(43)
for t,v in cp0.items():
 if t<197001:cp[t]=round(v*cp[197001]/cp0[197001],6)
assert len(cp)==788 and cp[202611]==116.2
def rev(f,s):
 out={}
 for x in pdf(f,j+'jukyu/seido/kyotsu/nenkingaku/20150401-01.files/'+s+'.pdf').splitlines():
  if re.match(r'^\s*(昭和|平成|令和)\s*(\d+|元)年\s*\d+月',x):
   d=ym(x)
   if d>=198010:out[d]=float(re.findall(r'\d+\.\d{3}',x)[0 if f=='old' else -1])
 return out
r=rev('rev','8_kounen');o=rev('old','juzengaku')
assert list(r)==list(o) and r[202604]==.921 and o[198010]==1.46
w={}
for doc in [pdf('h16',h+'topics/nenkin/zaisei/zaisei/report/pdf/all.pdf',47,47),pdf('report',h+'content/12500000/2024report.pdf',95,95)]:
 for y,x in re.findall(r'\((\d{4})\)\s+([\d,]+)',doc):
  if 1981<=int(y)<=2002:w[int(y)]=int(x.replace(',',''))
d=pdf('001313778',h+'content/12501000/001313778.pdf',12,12)
for line in d.splitlines():
 m=re.search(r'\((20\d\d)\)\s+(.+)',line)
 if m and int(m[1]) not in w:w[int(m[1])]=int(m[2].split()[3].replace(',',''))
w.update({2019:370862,2020:368684})
for i,x in enumerate([4479701,4542589,4606395,4691345,4802046]):w[2021+i]=x/12
assert len(w)==45 and w[2003]==375064 and w[2018]==368694
rates={198010:[106,89],198510:[124,113],198610:[124,114.5],198710:[124,116],198810:[124,117.5],198910:[124,119],199001:[143,138],199101:[145,141.5],199201:[145,143],199301:[145,144.5],199401:[145,145],199411:[165,165],199610:[173.5,173.5],200304:[135.8,135.8]}
for i in range(1,15):
 rate=round(min(183,135.8+i*3.54),2)
 rates[(2003+i)*100+(10 if i==1 else 9)]=[rate,rate]
# Derive April-to-April survival from period tables, returning only cohort-specific estimates.
life=openpyxl.load_workbook(src('lt.xlsx',k+'pp-zenkoku/j/zenkoku2023/db_zenkoku2023/s_tables/ATable7.xlsx'),read_only=True,data_only=True)
surv={}
for s in ['m','f']:
 q={};ex={}
 for row in src(s,k+'p-toukei/JMD/00/STATS/'+s+'ltper_1x1.txt').read_text().splitlines()[3:]:
  line=row.split()
  if line and line[0].isdigit() and int(line[0])<=2025:q[int(line[0]),int(line[1].strip('+'))]=float(line[3])
 for y in range(2026,2071):
  sh=life[f'AT7({y-2019})'+s.upper()]
  for row in list(sh.values)[5:60]:
   for i in [0,6]:
    age=row[i]
    if isinstance(age,int):q[y,age]=row[i+1]
    elif str(age).startswith('105'):ex[y]=row[i+4]
 surv[s]={}
 for b in range(1941,2011):
  vect=[1]
  for a in range(20,120):
   z=1
   for yr,m in [(b+a,9),(b+a+1,3)]:
    y=min(yr,2070)
    z*=(1-q[y,a])**(m/12) if a<105 else math.exp(-m/12/ex[y])
   vect.append(vect[-1]*z)
  surv[s][b]=[round(x,12) for x in vect]
D=dict(premium=premium,basic=basic,cpi=cp,rev=r,old=o,wage=w,rates=rates,surv=surv,slide={2026:36,2027:35.8,2028:35.5,2029:35.3,2030:35,2035:33.4,2040:31.4,2050:27.6,2057:25.5})
Path('inputs.json').write_text(json.dumps(D,separators=(',',':'),sort_keys=True))
print(premium,w,len(r),len(o),ex[2070])
