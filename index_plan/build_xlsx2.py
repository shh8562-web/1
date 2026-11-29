import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as CL
from openpyxl.chart import LineChart, Reference
C,dep,T,Y0=pd.read_pickle("sim2.pkl"); Y=pd.read_pickle("yearly2.pkl")
C["반반: 추천 50:50 + 단타 B (50%) + S&P500 보유 (50%)"]=(C["추천 50:50 + 단타 B"]+C["S&P500(SPY) 매년 1월 매수·보유, 원화 기준"])/2
Y["반반: 추천 50:50 + 단타 B (50%) + S&P500 보유 (50%)"]=(Y["추천 50:50 + 단타 B"]+Y["S&P500(SPY) 매년 1월 매수·보유, 원화 기준"])/2
order=["추천 50:50 + 단타 B","추천 50:50 (단타 없음)","공격 레버리지 + 단타 B","공격 레버리지 (단타 없음)","안정 KODEX200 + 단타 B","안정 KODEX200 (단타 없음)",
 "반반: 추천 50:50 + 단타 B (50%) + S&P500 보유 (50%)","S&P500(SPY) 매년 1월 매수·보유, 원화 기준","SPY 배당포함","KODEX 200 그냥 보유","레버리지 그냥 보유",
 "추천 50:50 + 단타 B(레버리지로)","공격 레버리지 + 단타 B(레버리지로)","추천 50:50 + 단타 A+B (참고·재현 불가)"]
label={"SPY 배당포함":"S&P500(SPY) 배당 재투자 포함, 원화 기준"}
F="Arial"; BLUE=Font(name=F,color="0000FF"); BLK=Font(name=F); BOLD=Font(name=F,bold=True); GRAY=Font(name=F,italic=True,color="808080")
HDR=PatternFill("solid",fgColor="1F3864"); HF=Font(name=F,bold=True,color="FFFFFF"); HL=PatternFill("solid",fgColor="FFF2CC")
def hdr(ws,cols,h=48):
    for j,c in enumerate(cols,1):
        x=ws.cell(1,j,c); x.font=HF; x.fill=HDR; x.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
    ws.row_dimensions[1].height=h
wb=Workbook(); s=wb.active; s.title="요약"
hdr(s,["전략","총 원금(원)","최종 평가금액(원)","총 수익금(원)","원금 대비","연수익률(입금 효과 제외)","최대 낙폭","최악의 해","손실 연도"])
idx=C["추천 50:50 + 단타 B"].index
for i,nm in enumerate(order,start=2):
    if nm=="SPY 배당포함":
        V=None; fin=Y[nm].iloc[-1]
    else: V=C[nm]; fin=V.iloc[-1]
    s.cell(i,1,label.get(nm,nm)).font=BOLD if i in (2,8) else BLK
    s.cell(i,2,float(dep.sum())).font=BLUE; s.cell(i,3,round(float(fin))).font=BLUE
    s.cell(i,4,f"=C{i}-B{i}"); s.cell(i,5,f"=C{i}/B{i}")
    if V is not None:
        r=(V-dep)/V.shift()-1; r.iloc[0]=0; tw=(1+r).cumprod(); yrr=(1+r).groupby(r.index.year).prod()-1
        for j,v in ((6,tw.iloc[-1]**(1/((idx[-1]-idx[0]).days/365.25))-1),(7,((tw/tw.cummax())-1).min()),(8,yrr.min()),(9,int((yrr<0).sum()))):
            x=s.cell(i,j,round(float(v),4)); x.font=BLUE
    for j,f in ((2,'#,##0'),(3,'#,##0'),(4,'#,##0'),(5,'0.00"배"'),(6,'0.0%'),(7,'0.0%'),(8,'0.0%'),(9,'0')): s.cell(i,j).number_format=f
    if i in (2,8):
        for j in range(1,10): s.cell(i,j).fill=HL
n=len(order)+1
notes=["조건: 2007-01-02부터 매년 1월 첫 거래일 1,000만 원(총 2억), 2026-11-27 평가. 수수료 편도 0.025%, 정수 주식. 파란색은 시뮬레이션(simulate2.py) 결과.",
"추세: 코스피 종가 > 40일선이면 보유(종가 체결), 아래면 현금. 레버리지 상장(2010-02) 전 레버리지 몫은 KODEX 200.",
"단타 B(실행 가능): 추세 OFF 기간, 전날 S&P500 ≤ -1.5%이면 KODEX 200을 장 시작 동시호가 매수 → 장 마감 동시호가 매도. 연 평균 약 11회.",
"단타 A+B는 참고용: A는 시가를 알아야 판단하는데 그 시가에 사야 하므로 실제 재현 불가.",
"S&P500: 매년 1월 원화를 달러로 바꿔 SPY 매수 후 보유(환율 914원 → 1,344원 반영, 환전 비용 제외). 기본은 가격만(배당 제외, KODEX와 같은 조건). 배당 재투자 포함 시 10.97억.",
"세금: KODEX 200·레버리지 매매차익은 일반적으로 비과세. 해외 상장 SPY는 매도 시 연 250만 원 초과 차익에 22% → 배당 포함 10.97억은 세후 약 8.99억, 가격만 8.69억은 세후 약 7.22억.",
"주의: 2024년 말에는 S&P500(7.50억)이 추천+단타 B(2.81억)를 크게 앞섰음. 한국 전략이 역전한 것은 2025년 코스피 급등과 2026년 하반기 급락 회피 덕분으로, 평가 시점에 따라 순위가 바뀜. 자체 백테스트이며 투자 권유가 아님."]
for j,t in enumerate(notes): s.cell(n+2+j,1,t).font=GRAY if j else BOLD
s.column_dimensions["A"].width=52
for j in range(2,10): s.column_dimensions[CL(j)].width=16
y=wb.create_sheet("연도별")
cols=["연도","누적 원금(원)"]+[label.get(nm,nm) for nm in order]
hdr(y,cols,80)
for r,(yy,row) in enumerate(Y.iterrows(),start=2):
    y.cell(r,1,str(yy)); x=y.cell(r,2,f"=10000000*({r}-1)"); x.number_format='#,##0'
    for j,nm in enumerate(order,start=3):
        x=y.cell(r,j,round(float(row[nm]))); x.font=BLUE; x.number_format='#,##0'
        if nm in ("추천 50:50 + 단타 B","S&P500(SPY) 매년 1월 매수·보유, 원화 기준"): x.fill=HL
last=1+len(Y)
y.cell(last+1,1,"연말 평가금액(원금 포함). 누적 원금은 매년 1,000만 원 입금 기준 수식. 2026년은 11월 27일 평가.").font=GRAY
y.column_dimensions["A"].width=7; y.column_dimensions["B"].width=14
for j in range(3,3+len(order)): y.column_dimensions[CL(j)].width=16
y.freeze_panes="C2"
ch=LineChart(); ch.title="연말 평가금액(원)"; ch.height=11; ch.width=26; ch.roundedCorners=False
for col in [2]+[3+order.index(nm) for nm in ("추천 50:50 + 단타 B","공격 레버리지 + 단타 B","반반: 추천 50:50 + 단타 B (50%) + S&P500 보유 (50%)","S&P500(SPY) 매년 1월 매수·보유, 원화 기준","KODEX 200 그냥 보유")]:
    ch.add_data(Reference(y,min_col=col,min_row=1,max_row=last),titles_from_data=True)
ch.set_categories(Reference(y,min_col=1,min_row=2,max_row=last)); ch.legend.position="b"; ch.legend.overlay=False; ch.title.overlay=False
ch.x_axis.delete=False; ch.y_axis.delete=False; ch.y_axis.number_format='#,##0'; y.add_chart(ch,f"A{last+3}")
wb.save("단타포함_SP500비교_20년.xlsx"); print("ok")
