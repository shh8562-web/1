import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as CL
from openpyxl.chart import LineChart, Reference
out,logs,dep=pd.read_pickle("sim.pkl")
F="Arial"; BLUE=Font(name=F,color="0000FF"); BLK=Font(name=F); GRN=Font(name=F,color="008000"); BOLD=Font(name=F,bold=True)
HDR=PatternFill("solid",fgColor="1F3864"); HF=Font(name=F,bold=True,color="FFFFFF"); GRAY=Font(name=F,italic=True,color="808080"); HL=PatternFill("solid",fgColor="FFF2CC")
FEE=0.00025
names=list(out); short={n:n.split(":")[0] if ":" in n else n for n in names}
def hdr(ws,row,cols,height=32):
    for j,h in enumerate(cols,1):
        x=ws.cell(row,j,h); x.font=HF; x.fill=HDR; x.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
    ws.row_dimensions[row].height=height
wb=Workbook()
# ---------- 연도별 ----------
y=wb.active; y.title="연도별"
idx=out[names[0]].index; YE=idx.to_series().groupby(idx.year).last()
cols=["연도","연말(평가)일","입금액(원)","누적 원금(원)"]
for n in names: cols+= [f"{n}\n평가금액(원)", f"{n}\n수익금(원)"]
hdr(y,1,cols,60)
for r,(yy,d) in enumerate(YE.items(),start=2):
    y.cell(r,1,str(yy)).font=BLK; y.cell(r,2,d.date()).number_format="yyyy-mm-dd"
    y.cell(r,3,float(dep.loc[str(yy)].sum())).font=BLUE; y.cell(r,3).number_format='#,##0'
    y.cell(r,4,f"=SUM($C$2:C{r})").number_format='#,##0'
    for j,n in enumerate(names):
        vc=5+2*j; x=y.cell(r,vc,round(float(out[n].평가금액.loc[d]))); x.font=BLUE; x.number_format='#,##0'
        y.cell(r,vc+1,f"={CL(vc)}{r}-$D{r}").number_format='#,##0;[Red]-#,##0'
        if j==0:
            y.cell(r,vc).fill=HL; y.cell(r,vc+1).fill=HL
last=1+len(YE)
y.cell(last+1,1,"평가금액(파란색)은 simulate.py의 실매매 시뮬레이션 결과(정수 주식, 수수료 편도 0.025%, 연말 종가 평가). 2026년은 11월 27일 평가.").font=GRAY
y.column_dimensions["A"].width=7; y.column_dimensions["B"].width=12; y.column_dimensions["C"].width=13; y.column_dimensions["D"].width=14
for j in range(5,5+2*len(names)): y.column_dimensions[CL(j)].width=17
y.freeze_panes="E2"
ch=LineChart(); ch.title="연말 평가금액 vs 누적 원금(원)"; ch.height=10; ch.width=26; ch.roundedCorners=False
ch.add_data(Reference(y,min_col=4,min_row=1,max_row=last),titles_from_data=True)
for j in range(len(names)): ch.add_data(Reference(y,min_col=5+2*j,min_row=1,max_row=last),titles_from_data=True)
ch.set_categories(Reference(y,min_col=1,min_row=2,max_row=last)); ch.legend.position="b"; ch.legend.overlay=False; ch.title.overlay=False
ch.x_axis.delete=False; ch.y_axis.delete=False; ch.y_axis.number_format='#,##0'; y.add_chart(ch,f"A{last+3}")
# ---------- 요약 ----------
s=wb.create_sheet("요약",0)
s["A1"]="코스피 지수 ETF 20년 비교: 매년 1월 1,000만 원 투자 (2007-01 ~ 2026-11)"; s["A1"].font=Font(name=F,bold=True,size=14)
hdr(s,3,["전략","총 원금(원)","최종 평가금액(원)","총 수익금(원)","원금 대비 배수","전략 연수익률(입금 효과 제외)","최대 낙폭","최악의 해","손실 연도 수"],45)
def tw_stats(n):
    V=out[n].평가금액; r=(V-dep)/V.shift()-1; r.iloc[0]=0; tw=(1+r).cumprod(); yrs=(idx[-1]-idx[0]).days/365.25
    yrr=(1+r).groupby(r.index.year).prod()-1
    return tw.iloc[-1]**(1/yrs)-1, ((tw/tw.cummax())-1).min(), yrr.min(), int((yrr<0).sum())
for i,n in enumerate(names,start=4):
    vc=CL(5+2*(i-4)); c,m,w,lc=tw_stats(n)
    s.cell(i,1,n).font=BOLD if i==4 else BLK
    s.cell(i,2,f"=연도별!D{last}").number_format='#,##0'; s.cell(i,3,f"=연도별!{vc}{last}").number_format='#,##0'
    s.cell(i,4,f"=C{i}-B{i}").number_format='#,##0'; s.cell(i,5,f"=C{i}/B{i}").number_format='0.00"배"'
    for j,v,f in ((6,c,'0.0%'),(7,m,'0.0%'),(8,w,'0.0%'),(9,lc,'0')):
        x=s.cell(i,j,round(float(v),4)); x.font=BLUE; x.number_format=f
    for j in (2,3): s.cell(i,j).font=GRN
    if i==4:
        for j in range(1,10): s.cell(i,j).fill=HL
s["A10"]="파란색 수치는 일별 시뮬레이션 결과(simulate.py)에서 계산한 값. 최대 낙폭·연수익률은 입금 효과를 뺀 시간가중 기준."; s["A10"].font=GRAY
notes=["읽는 법",
"• 추천(40일선 + 50:50)은 KODEX 200 그냥 보유보다 최대 낙폭이 작고(-39% vs -53%), 최악의 해도 -23%로 보유(-38%)보다 작았음.",
"• 다만 20개 연말 중 17번은 그냥 보유보다 평가금액이 적었음. 최종 금액이 앞선 것은 2008년과 2026년 하반기 급락을 피한 덕분임. 이 방법은 '큰 하락을 피하는 보험'이며, 평상시에는 보유보다 뒤처질 수 있음.",
"• 2026년 6월 고점 시점에는 KODEX 200 보유 13.6억, 추천 15.7억이었음(코어-위성 계산 기준). 평가 시점에 따라 순위가 바뀜.",
"• 레버리지 상장(2010-02-22) 전에는 레버리지 몫도 KODEX 200으로 보유. 현금 이자·분배금·세금 제외. 자체 백테스트이며 투자 권유가 아님."]
for i,t in enumerate(notes): s.cell(12+i,1,t).font=BOLD if i==0 else BLK
s.column_dimensions["A"].width=44
for j in range(2,10): s.column_dimensions[CL(j)].width=16
# ---------- 매매이력(추천) ----------
h=wb.create_sheet("매매이력(추천)")
T=logs[names[0]].copy()
hdr(h,1,["번호","날짜","구분","종목","가격(원)","수량(주)","거래 금액(원, 수수료 반영)","메모"])
for i,t in enumerate(T.itertuples(),start=2):
    h.cell(i,1,i-1); h.cell(i,2,t.날짜.date()).number_format="yyyy-mm-dd"; h.cell(i,3,t.구분); h.cell(i,4,t.종목)
    if t.구분=="입금":
        h.cell(i,7,float(t.금액)).font=BLUE; h.cell(i,8,"매년 1월 첫 거래일 입금")
    else:
        h.cell(i,5,float(t.가격)).font=BLUE; h.cell(i,6,int(t.수량)).font=BLUE
        h.cell(i,7,f"=F{i}*E{i}*(1+요약!$B$22)" if t.구분=="매수" else f"=F{i}*E{i}*(1-요약!$B$22)")
        h.cell(i,8,"코스피 종가 > 40일선 → 진입" if t.구분=="매수" else "코스피 종가 < 40일선 → 전량 매도")
    for j in (5,7): h.cell(i,j).number_format='#,##0'
    h.cell(i,6).number_format='#,##0'
s["A21"]="수수료 가정"; s["A22"]="편도 수수료(매매이력 시트 거래 금액에 사용)"; s["B22"]=FEE; s["B22"].font=BLUE; s["B22"].number_format='0.000%'
s["C22"]="사용자 가정(ETF 온라인 수수료 수준). 국내 주식형 ETF 매도세 없음"; s["C22"].font=GRAY
h.freeze_panes="C2"; h.auto_filter.ref=f"A1:H{len(T)+1}"
for j,w in enumerate([6,12,7,26,11,10,20,30],1): h.column_dimensions[CL(j)].width=w
# ---------- 진입·청산 요약(추천) ----------
c=wb.create_sheet("진입청산(추천)")
V=out[names[0]]; st=V.상태; chg=st!=st.shift()
cycles=[]; start=None
for d,v in st.items():
    if v=="보유" and start is None: start=d
    if v=="현금" and start is not None:
        cycles.append((start,d)); start=None
if start is not None: cycles.append((start,None))
hdr(c,1,["번호","진입일(종가 매수)","청산일(종가 매도)","보유 거래일","진입 시 코스피","청산 시 코스피","코스피 등락률","비고"])
k=pd.read_csv("/home/user/1/backtest3/data/KOSPI.csv",index_col=0,parse_dates=True).close
for i,(a,b) in enumerate(cycles,start=2):
    c.cell(i,1,i-1); c.cell(i,2,a.date()).number_format="yyyy-mm-dd"
    if b is not None: c.cell(i,3,b.date()).number_format="yyyy-mm-dd"
    c.cell(i,4,len(V.loc[a:b]) if b is not None else len(V.loc[a:]))
    c.cell(i,5,float(k.loc[a])).font=BLUE
    if b is not None: c.cell(i,6,float(k.loc[b])).font=BLUE; c.cell(i,7,f"=F{i}/E{i}-1").number_format='0.0%;[Red]-0.0%'
    else: c.cell(i,8,"평가일 기준 보유 중")
    for j in (5,6): c.cell(i,j).number_format='#,##0.00'
n=len(cycles)+1
c.cell(n+2,1,"요약"); c.cell(n+2,1).font=BOLD
c.cell(n+3,1,"진입 횟수"); c.cell(n+3,2,f"=COUNT(A2:A{n})")
c.cell(n+4,1,"코스피 상승 구간 비율"); c.cell(n+4,2,f"=COUNTIF(G2:G{n},\">0\")/COUNT(G2:G{n})"); c.cell(n+4,2).number_format='0.0%'
c.cell(n+5,1,"평균 보유 거래일"); c.cell(n+5,2,f"=AVERAGE(D2:D{n})"); c.cell(n+5,2).number_format='0.0'
for j,w in enumerate([6,16,16,11,14,14,13,20],1): c.column_dimensions[CL(j)].width=w
c.freeze_panes="B2"
wb.save("지수ETF_20년_매년1천만원.xlsx"); print("saved", len(T), "log rows,", len(cycles), "cycles")
