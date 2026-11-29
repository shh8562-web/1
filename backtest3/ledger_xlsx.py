import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
T=pd.read_pickle("ledger.pkl")
e=pd.read_csv("data/069500.csv",index_col=0,parse_dates=True).close
S0=pd.Timestamp("2006-11-27"); END=pd.Timestamp("2026-11-27")
F="Arial"; BLUE=Font(name=F,color="0000FF"); BLK=Font(name=F); BOLD=Font(name=F,bold=True); GRN=Font(name=F,color="008000")
HDR=PatternFill("solid",fgColor="1F3864"); HF=Font(name=F,bold=True,color="FFFFFF"); YEL=PatternFill("solid",fgColor="FFFF00")
thin=Side(style="thin",color="D9D9D9")
wb=Workbook()
# ---------- 요약(입력) ----------
s=wb.active; s.title="요약"
s["A1"]="천만 원 20년 투자 시뮬레이션: 코스피 40일선 추세 + 미국 연계 단타"; s["A1"].font=Font(name=F,bold=True,size=14)
inputs=[("초기 투자금(원)",10_000_000,'#,##0'),("편도 수수료(매수·매도 각각)",0.00025,'0.000%'),("시작일","2006-11-27",None),("종료일(평가일)","2026-11-27",None)]
for r,(k_,v,fmt) in enumerate(inputs,start=3):
    s.cell(r,1,k_).font=BLK; c=s.cell(r,2,v); c.font=BLUE; c.fill=YEL if r in (3,4) else PatternFill()
    if fmt: c.number_format=fmt
s["C3"]="← 바꾸면 전체 재계산"; s["C4"]="← 사용자 가정(증권사 ETF 수수료 수준). 국내 주식형 ETF는 매도세 없음"; s["C3"].font=s["C4"].font=Font(name=F,italic=True,color="808080")
s["A8"]="결과"; s["A8"].font=BOLD
res=[("최종 평가금액(원)","=연도별!C{L}",'#,##0'),("총 수익금(원)","=B9-B3",'#,##0'),("누적 수익률","=B9/B3-1",'0.0%'),
     ("연평균 수익률(CAGR)","=(B9/B3)^(1/20)-1",'0.00%'),("최대 낙폭(연말 기준 아님, 참고)", "아래 비고 참고", None),
     ("비교: KODEX 200 그냥 보유 최종(원)","=연도별!H{L}",'#,##0'),("비교: 보유 CAGR","=(B14/B3)^(1/20)-1",'0.00%'),
     ("총 매매 건수","=COUNTA(매매이력!B2:B{N})",'#,##0'),("  추세 보유","=COUNTIF(매매이력!B2:B{N},\"추세*\")",'#,##0'),
     ("  단타 A(강한 출발)","=COUNTIF(매매이력!B2:B{N},\"단타 A*\")",'#,##0'),("  단타 B(미국 급락·갭하락)","=COUNTIF(매매이력!B2:B{N},\"단타 B*\")",'#,##0'),
     ("수익 거래 비율(승률)","=COUNTIF(매매이력!R2:R{N},\">0\")/B16",'0.0%')]
s["A13"]=""
nT=len(T)+1
years=list(range(2006,2027)); L=2+len(years)  # 연도별 마지막 행
for r,(k_,f,fmt) in enumerate(res,start=9):
    s.cell(r,1,k_).font=BLK; c=s.cell(r,2,f.format(L=L,N=nT)); c.font=GRN if "!" in f else BLK
    if fmt: c.number_format=fmt
s["A23"]="규칙"; s["A23"].font=BOLD
rules=["1) 코스피 종가가 40일 이동평균 위로 올라온 날 종가에 KODEX 200 전액 매수, 40일선 아래로 내려온 날 종가에 전액 매도.",
"2) 40일선 아래(현금) 기간에는 매일 아침 아래 조건을 확인해 시가 매수 → 당일 종가 매도.",
"   A: KODEX 200 시가 갭 ≥ (전날 S&P500 등락 × 0.51) + 1%p   (미국 영향보다 강하게 출발)",
"   B: 전날 S&P500 ≤ -1% 이고 KODEX 200 갭하락 출발",
"3) 매번 잔고 전액으로 정수 주식 매수(남는 현금은 보유). 현금 이자·ETF 분배금(배당)은 제외.",
"자료: 네이버 수정주가(KOSPI, KODEX 200 069500), Yahoo Finance(S&P500). 자체 백테스트이며 투자 권유가 아님."]
for i,t in enumerate(rules): s.cell(24+i,1,t).font=BLK
s["A13"].value="최대 낙폭(일별, 참고)"; 
s.column_dimensions["A"].width=38; s.column_dimensions["B"].width=18; s.column_dimensions["C"].width=60
# ---------- 매매이력 ----------
h=wb.create_sheet("매매이력")
cols=["번호","구분","매수일","매수 시점","매수가(원)","매도일","매도 시점","매도가(원)","보유 거래일","매수 근거","매도 근거",
      "매수 전 잔고(원)","매수 수량(주)","매수 금액(수수료 포함)","남은 현금","매도 금액(수수료 차감)","매도 후 잔고(원)","손익(원)","수익률"]
for j,c in enumerate(cols,1):
    x=h.cell(1,j,c); x.font=HF; x.fill=HDR; x.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
for i,t in enumerate(T.itertuples(),start=2):
    vals=[i-1,t.구분,t.매수일.date(),t.매수시점,t.매수가,t.매도일.date(),t.매도시점,t.매도가,t.보유일수,t.근거,t.청산근거]
    for j,v in enumerate(vals,1):
        c=h.cell(i,j,v); c.font=BLUE if j in (5,8) else BLK
    h.cell(i,3).number_format=h.cell(i,6).number_format="yyyy-mm-dd"
    h.cell(i,5).number_format=h.cell(i,8).number_format="#,##0"
    h.cell(i,12,"=요약!$B$3" if i==2 else f"=Q{i-1}").font=GRN if i==2 else BLK
    h.cell(i,13,f"=INT(L{i}/(E{i}*(1+요약!$B$4)))")
    h.cell(i,14,f"=M{i}*E{i}*(1+요약!$B$4)")
    h.cell(i,15,f"=L{i}-N{i}")
    h.cell(i,16,f"=M{i}*H{i}*(1-요약!$B$4)")
    h.cell(i,17,f"=O{i}+P{i}")
    h.cell(i,18,f"=Q{i}-L{i}")
    h.cell(i,19,f"=R{i}/L{i}")
    for j in (12,14,15,16,17,18): h.cell(i,j).number_format='#,##0;[Red]-#,##0'
    h.cell(i,13).number_format='#,##0'; h.cell(i,19).number_format='0.00%;[Red]-0.00%'
    if t.구분.startswith("추세"): 
        for j in range(1,20): h.cell(i,j).fill=PatternFill("solid",fgColor="EAF1FB")
h.freeze_panes="C2"; h.auto_filter.ref=f"A1:S{nT}"
for j,w in enumerate([6,22,11,9,11,11,13,11,9,44,34,15,11,17,12,17,16,14,9],1): h.column_dimensions[get_column_letter(j)].width=w
h.row_dimensions[1].height=32
h.cell(nT+2,1,"매수가·매도가(파란색)는 실제 KODEX 200 시세(입력값). 매수 수량은 잔고 전액으로 살 수 있는 정수 주식. 마지막 추세 보유 건이 '보유 중(평가)'이면 평가일 종가로 평가.").font=Font(name=F,italic=True,color="808080")
# ---------- 연도별 ----------
y=wb.create_sheet("연도별",1)
yc=["연도","연말(평가)일","연말 평가금액(원)","연간 수익금(원)","연간 수익률","누적 수익률","KODEX 200 연말 종가(원)","비교: 그냥 보유 평가금액(원)","보유 연간 수익률","상태(연말)"]
for j,c in enumerate(yc,1):
    x=y.cell(1,j,c); x.font=HF; x.fill=HDR; x.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
y.cell(2,1,"시작"); y.cell(2,2,S0.date()); y.cell(2,3,"=요약!B3").font=GRN
y.cell(2,7,float(e.loc[:S0].iloc[-1])).font=BLUE; y.cell(2,8,"=요약!B3").font=GRN; y.cell(2,10,"투자 시작")
# 보유 비교: 시작일 종가로 정수 주식
y["L1"]="보유 비교 수량(주)"; y["L1"].font=BOLD; y["L2"]="=INT(요약!B3/(G2*(1+요약!B4)))"; y["M1"]="남은 현금"; y["M1"].font=BOLD; y["M2"]="=요약!B3-L2*G2*(1+요약!B4)"
y["L2"].number_format=y["M2"].number_format='#,##0'
pyval=[]
for r,yr in enumerate(years,start=3):
    ye=min(pd.Timestamp(f"{yr}-12-31"),END); ye=e.loc[:ye].index[-1]; px=float(e.loc[ye])
    y.cell(r,1,str(yr)); y.cell(r,2,ye.date()); y.cell(r,7,px).font=BLUE
    # 연말에 보유 중인 추세 거래?
    op=T[(T.구분.str.startswith("추세"))&(T.매수일<=ye)&((T.매도일>ye)|((T.매도일==ye)&(T.매도시점!="종가")))]
    if ye==END and len(op)==0: op=T[(T.매도시점!="종가")]
    if len(op):
        ri=op.index[0]+2
        y.cell(r,3,f"=매매이력!O{ri}+매매이력!M{ri}*G{r}"); y.cell(r,10,"추세 보유 중")
    else:
        done=T[T.매도일<=ye]; ri=done.index[-1]+2
        y.cell(r,3,f"=매매이력!Q{ri}"); y.cell(r,10,"현금")
    y.cell(r,3).font=GRN
    y.cell(r,4,f"=C{r}-C{r-1}"); y.cell(r,5,f"=C{r}/C{r-1}-1"); y.cell(r,6,f"=C{r}/$C$2-1")
    y.cell(r,8,f"=$L$2*G{r}+$M$2"); y.cell(r,9,f"=H{r}/H{r-1}-1")
for r in range(2,3+len(years)):
    y.cell(r,2).number_format="yyyy-mm-dd"
    for j in (3,4,7,8): y.cell(r,j).number_format='#,##0;[Red]-#,##0'
    for j in (5,6,9): y.cell(r,j).number_format='0.0%;[Red]-0.0%'
    for j in range(1,11):
        if y.cell(r,j).font==Font(): y.cell(r,j).font=BLK
y.cell(L+1,1,"2006년은 11월 27일 시작, 2026년은 11월 27일 평가. 연말 보유 중이면 '남은 현금 + 수량 × 연말 종가'로 평가(매도 수수료 미차감).").font=Font(name=F,italic=True,color="808080")
for j,w in enumerate([8,12,18,16,11,11,16,20,12,13,2,16,12],1): y.column_dimensions[get_column_letter(j)].width=w
y.row_dimensions[1].height=32; y.freeze_panes="B2"
ch=LineChart(); ch.title="연말 평가금액(원): 전략 vs 그냥 보유"; ch.height=9; ch.width=22; ch.roundedCorners=False
ch.add_data(Reference(y,min_col=3,min_row=1,max_row=L),titles_from_data=True); ch.add_data(Reference(y,min_col=8,min_row=1,max_row=L),titles_from_data=True)
ch.set_categories(Reference(y,min_col=1,min_row=2,max_row=L)); ch.legend.position="b"; ch.legend.overlay=False; ch.title.overlay=False
ch.x_axis.delete=False; ch.y_axis.delete=False; ch.y_axis.number_format='#,##0'
y.add_chart(ch,"A26")
# 요약 MDD: 일별 계산값(참고) — 파이썬 계산, 근거 명시
wb.save("천만원_20년_매매이력.xlsx"); print("saved", nT-1, "rows")
