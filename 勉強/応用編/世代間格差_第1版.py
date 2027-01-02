"""第1版の cohorts.csv から記事の図と主要な比較を再現する。Python 3、matplotlib、日本語フォントが必要。"""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, ticker

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "検証" / "世代間格差" / "cohorts.csv"
OUT = HERE / "図"
OUT.mkdir(exist_ok=True)
fonts = {f.name for f in font_manager.fontManager.ttflist}
font = next((f for f in ["Noto Sans CJK JP", "Noto Sans JP", "Hiragino Sans", "Yu Gothic", "Meiryo", "IPAexGothic"] if f in fonts), None)
if not font:
    raise SystemExit("Noto Sans CJK JP などの日本語フォントをインストールしてください。")
ink, muted, teal, orange = "#183548", "#466075", "#00766C", "#AC4C15"
plt.rcParams.update({"font.family":font, "font.size":13, "text.color":ink, "axes.labelcolor":ink,
                     "xtick.color":muted, "ytick.color":muted, "axes.spines.top":False,
                     "axes.spines.right":False, "axes.spines.left":False, "axes.edgecolor":"#B7C8D0",
                     "xtick.major.size":0, "ytick.major.size":0})
with DATA.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
data = {(r["制度"],r["性別"],int(r["生年"]),r["シナリオ"],r["寿命"],r["会社負担算入割合"]):r for r in rows}
assert len(data)==len(rows)==1035
def row(year, plan="N", sex="m", scene="slide", life="生存確率", share="1"):
    return data[plan,sex,year,scene,life,share]

def style(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DCE5E8", linewidth=.85)
    ax.tick_params(pad=7, labelsize=12)

def title(fig, headline, sub, y):
    fig.text(.095,.955,headline,weight="bold",fontsize=19,va="top")
    fig.text(.095,y,sub,fontsize=12,color=muted,va="top")

def foot(fig, message):
    fig.text(.095,.034,message,color=muted,fontsize=10.8)
    fig.text(.97,.034,"非公式試算　｜　第1版",ha="right",fontsize=10.8,color=muted,weight="bold")

def save(fig, i):
    fig.savefig(OUT / f"世代間格差_v1_{i}.png",dpi=165,facecolor="white")
    plt.close(fig)

fig,ax=plt.subplots(figsize=(10.6,5.9))
fig.subplots_adjust(left=.10,right=.975,bottom=.18,top=.77)
title(fig,"生まれ年によって、保険料と給付はどう変わるか","国民年金・男性　｜　20歳時点の生涯期待額（万円、2025年度価格）",.87)
style(ax)
ax.set(xlim=(1940,2021),ylim=(0,1800),xticks=[1941,1950,1960,1970,1980,1990,2000,2010],yticks=[0,400,800,1200,1600])
ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
ax.set_xlabel("生まれ年",labelpad=5,fontsize=12)
years=list(range(1941,2011))
for year in [1950,1990]:
    ax.axvline(year,color="#AEC3C9",lw=1,ls=":")
for col,name,c,offset in [("給付実質","老齢給付",teal,10),("計上保険料実質","保険料",orange,-24)]:
    values=[float(row(y)[col])/10000 for y in years]
    ax.plot(years,values,c=c,lw=3)
    ax.text(2011,values[-1],name,va="center",color=c,weight="bold")
    for year in [1950,1990]:
        value=values[year-1941]
        ax.plot(year,value,"o",ms=8,mec="white",mew=1.5,c=c)
        ax.annotate(f"{value:,.0f}",(year,value),xytext=(0,offset),textcoords="offset points",
                    ha="center",color=c,weight="bold",bbox=dict(fc="white",ec="none",pad=1.0))
foot(fig,"生存確率を反映。実質賃金は年0.5%上昇、基礎年金の調整あり。")
save(fig,1)

fig,axes=plt.subplots(2,1,figsize=(10.6,8.5))
fig.subplots_adjust(left=.10,right=.965,bottom=.13,top=.785,hspace=.51)
title(fig,"実質内部収益率（IRR）を生まれ年別に比べる","老齢給付と保険料から計算した年率。上下で縦軸の目盛りが異なる。",.895)
for ax,plan,heading,limit,step in [(axes[0],"N","国民年金",7,2),(axes[1],"E","厚生年金（本人と会社の負担を合算）",1.3,.4)]:
    style(ax)
    ax.set_title(heading,loc="left",fontsize=14,pad=12,weight="bold",color=ink)
    ax.set(xlim=(1940,2012),ylim=(0,limit),xticks=[1941,1950,1960,1970,1980,1990,2000,2010])
    ax.yaxis.set_major_locator(ticker.MultipleLocator(step))
    ax.yaxis.set_major_formatter(ticker.PercentFormatter(100,decimals=0 if plan=="N" else 1))
    for sex,name,c,ls in [("m","男性","#205783","-"),("f","女性",orange,"--")]:
        start=1941 if plan=="N" else (1961 if sex=="m" else 1966)
        xs=list(range(start,2011))
        vals=[100*float(row(y,plan,sex)["実質IRR"]) for y in xs]
        ax.plot(xs,vals,label=name,lw=2.8,color=c,ls=ls)
        ax.plot(start,vals[0],"o",ms=6,color=c)
    ax.legend(loc="upper right",ncol=2,frameon=False,fontsize=12,borderaxespad=.2)
axes[1].set_xlabel("生まれ年",fontsize=12)
foot(fig,"厚生年金は男性1961年、女性1966年生まれから。報酬は男女共通。")
save(fig,2)
for y in [1950,1990]:
    r=row(y)
    print(y,"受給年数",round(float(r["受給年数"]),2),"受給1年当たり（万円）",round(float(r["給付実質"])/float(r["受給年数"])/1e4,1))
for key in ["計上保険料実質","給付実質","実質収支","純現在価値"]:
    print(key,"差額（万円）",round((float(row(1990)[key])-float(row(1950)[key]))/1e4))
for args in [{},{"life":"85"},{"scene":"wage"}]:
    a,b=[float(row(y,**args)["実質IRR"])*100 for y in (1950,1990)]
    print(args, f"{a:.2f}% → {b:.2f}%　差 {b-a:+.2f} ポイント")
