import pandas as pd, numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as CL
from openpyxl.chart import LineChart, Reference
R=pd.read_pickle("dep_returns.pkl"); ON=pd.read_pickle("dep_on.pkl"); DEP=pd.read_pickle("dep_flows.pkl")
F="Arial"; BLUE=Font(name=F,color="0000FF"); BLK=Font(name=F); GRN=Font(name=F,color="008000"); BOLD=Font(name=F,bold=True)
HDR=PatternFill("solid",fgColor="1F3864"); HF=Font(name=F,bold=True,color="FFFFFF"); YEL=PatternFill("solid",fgColor="FFFF00"); GRAY=Font(name=F,italic=True,color="808080")
names=list(R.columns); disp={"전략_KODEX200":"전략 + KODEX 200","전략_레버리지":"전략 + KODEX 레버리지","보유_KODEX200":"KODEX 200 그냥 보유","보유_레버리지":"KODEX 레버리지 그냥 보유"}
wb=Workbook(); s=wb.active; s.title="요약"
s["A1"]="매년 1월 1,000만 원 추가 투자 시 20년 비교 (2006-11-27 ~ 2026-11-27)"; s["A1"].font=Font(name=F,bold=True,size=14)
for r,(k,v,f) in enumerate([("초기 투자금(원)",10_000_000,'#,##0'),("매년 1월 추가 투자금(원)",10_000_000,'#,##0'),("편도 수수료",0.00025,'0.000%')],start=3):
    s.cell(r,1,k).font=BLK; c=s.cell(r,2,v); c.font=BLUE; c.number_format=f; c.fill=YEL
s["C3"]="← 노란 칸을 바꾸면 일별 시트부터 전부 재계산"; s["C3"].font=GRAY
s["C5"]="사용자 가정(ETF 수수료 수준). 국내 주식형 ETF 매도세 없음"; s["C5"].font=GRAY
n=len(R)+1; last=n
# 결과표
hdr=["항목"]+[disp[c] for c in names]
for j,h in enumerate(hdr,1):
    x=s.cell(8,j,h); x.font=HF; x.fill=HDR; x.alignment=Alignment(horizontal="center",wrap_text=True)
rows=[("총 투자 원금(원)","=SUM(일별!C2:C{n})",'#,##0',False),("최종 평가금액(원)","=일별!{col}{n}",'#,##0',True),
      ("총 수익금(원)","={L}10-{L}9",'#,##0',True),("원금 대비 배수","={L}10/{L}9",'0.00"배"',True),
      ("금액가중 연수익률(XIRR)","=XIRR({L}31:{L}52,$A$31:$A$52)",'0.00%',True),
      ("시간가중 연수익률(입금 효과 제외)","=(일별!{tw}{n})^(1/20)-1",'0.00%',True),
      ("최대 낙폭(시간가중, 일별)","=MIN(일별!{dd}2:{dd}{n})",'0.0%',True)]
vcols=["I","J","K","L"]; twcols=["M","N","O","P"]; ddcols=["Q","R","S","T"]
for i,(k,f,fmt,per) in enumerate(rows,start=9):
    s.cell(i,1,k).font=BLK
    for j,c in enumerate(names):
        L=CL(j+2); fx=f.format(n=n,col=vcols[j],L=L,tw=twcols[j],dd=ddcols[j]) if per else f.format(n=n)
        x=s.cell(i,j+2,fx); x.number_format=fmt; x.font=GRN if "일별" in fx else BLK
s["A17"]="주의"; s["A17"].font=BOLD
notes=["1) 전략 = 코스피 40일선 위에서는 ETF 보유, 아래에서는 현금 + 미국 연계 단타(A: 미국 대비 강한 출발, B: 미국 -1%↓ & 갭하락).",
"2) 입금은 매년 1월 첫 거래일 종가. 추세 ON이면 즉시 매수(수수료 반영), OFF면 현금 대기. 현금 이자·ETF 분배금 제외.",
"3) KODEX 레버리지는 2010-02-22 상장. 그 전(2006-11~2010-02)은 KODEX 200 일간 수익률 2배 - 연 3.9%(실제 상품과 맞춘 비용)로 합성.",
"4) 레버리지 전략의 큰 초과수익 중 상당 부분은 합성 구간(2008년 금융위기 회피 + 단타)에서 났음. 2010-03 이후만: 전략 레버리지 연 17.7% vs 레버리지 보유 10.3%, 전략 KODEX200 9.3% vs 보유 9.9%.",
"5) 실제 레버리지 ETF의 시가→종가 수익은 KODEX 200의 2배보다 컸음(시가 호가 형성 영향 가능). 단타 성과가 실제보다 좋게 나왔을 수 있음.",
"6) 레버리지 ETF 매수에는 증권사 사전교육·기본예탁금이 필요할 수 있음. 자체 백테스트이며 투자 권유가 아님."]
for i,t in enumerate(notes): s.cell(18+i,1,t).font=BLK
# XIRR 현금흐름표
s["A29"]="XIRR 현금흐름 (입금은 음수, 마지막 행은 최종 평가금액)"; s["A29"].font=BOLD
for j,h in enumerate(["날짜"]+[disp[c] for c in names],1):
    x=s.cell(30,j,h); x.font=HF; x.fill=HDR
dep_dates=list(DEP[DEP>0].index)
for i,d in enumerate(dep_dates,start=31):
    s.cell(i,1,d.date()).number_format="yyyy-mm-dd"
    ri=R.index.get_loc(d)+2
    for j in range(4):
        x=s.cell(i,j+2,f"=-일별!C{ri}"); x.number_format='#,##0;[Red]-#,##0'; x.font=GRN
fr=31+len(dep_dates)
s.cell(fr,1,R.index[-1].date()).number_format="yyyy-mm-dd"
for j in range(4):
    x=s.cell(fr,j+2,f"=일별!{vcols[j]}{n}"); x.number_format='#,##0'; x.font=GRN
assert fr==52, fr
s.column_dimensions["A"].width=34
for j in range(2,6): s.column_dimensions[CL(j)].width=22
# 일별 시트
d=wb.create_sheet("일별")
H=["날짜","1월 입금일(1=예)","입금액(원)","추세 ON(1=보유)"]+[f"일수익률: {disp[c]}" for c in names]+[f"평가금액: {disp[c]}" for c in names]+[f"시간가중 지수: {disp[c]}" for c in names]+[f"낙폭: {disp[c]}" for c in names]
for j,h in enumerate(H,1):
    x=d.cell(1,j,h); x.font=HF; x.fill=HDR; x.alignment=Alignment(wrap_text=True,vertical="center")
first=True
for i,(dt) in enumerate(R.index,start=2):
    d.cell(i,1,dt.date()).number_format="yyyy-mm-dd"
    flag=1 if (DEP.loc[dt]>0 and i>2) else 0
    d.cell(i,2,flag).font=BLUE
    d.cell(i,3,"=요약!$B$3" if i==2 else f"=B{i}*요약!$B$4").number_format='#,##0'
    d.cell(i,4,int(ON["전략_KODEX200"].loc[dt])).font=BLUE
    for j,c in enumerate(names):
        rc=CL(5+j); x=d.cell(i,5+j,float(R[c].loc[dt])); x.font=BLUE; x.number_format='0.000%'
        onref=f"D{i}" if c.startswith("전략") else "1"
        vc=CL(9+j)
        prev=f"{vc}{i-1}*(1+{rc}{i})+" if i>2 else ""
        d.cell(i,9+j,f"={prev}C{i}*(1-요약!$B$5*{onref})").number_format='#,##0'
        tc=CL(13+j); d.cell(i,13+j,"=1" if i==2 else f"={tc}{i-1}*(1+{rc}{i})").number_format='0.0000'
        dc=CL(17+j); d.cell(i,17+j,f"={tc}{i}/MAX({tc}$2:{tc}{i})-1").number_format='0.0%'
d.freeze_panes="B2"
for j in range(1,21): d.column_dimensions[CL(j)].width=14
d.row_dimensions[1].height=45
# 연도별
y=wb.create_sheet("연도별",1)
H=["연도","연말(평가)일","누적 원금(원)"]+[f"{disp[c]} 평가금액(원)" for c in names]+[f"{disp[c]} 수익금(원)" for c in names]+[f"{disp[c]} 연간 수익률(입금 제외)" for c in names]
for j,h in enumerate(H,1):
    x=y.cell(1,j,h); x.font=HF; x.fill=HDR; x.alignment=Alignment(horizontal="center",wrap_text=True,vertical="center")
YE=R.groupby(R.index.year).tail(1).index
for r,dt in enumerate(YE,start=2):
    ri=R.index.get_loc(dt)+2
    y.cell(r,1,str(dt.year)); y.cell(r,2,dt.date()).number_format="yyyy-mm-dd"
    y.cell(r,3,f"=SUM(일별!C$2:C{ri})").number_format='#,##0'; y.cell(r,3).font=GRN
    for j in range(4):
        x=y.cell(r,4+j,f"=일별!{vcols[j]}{ri}"); x.number_format='#,##0'; x.font=GRN
        y.cell(r,8+j,f"={CL(4+j)}{r}-$C{r}").number_format='#,##0;[Red]-#,##0'
        tc=twcols[j]
        prev_ri = R.index.get_loc(YE[r-3])+2 if r>2 else 2
        y.cell(r,12+j,f"=일별!{tc}{ri}/일별!{tc}{prev_ri}-1").number_format='0.0%;[Red]-0.0%'
        y.cell(r,12+j).font=GRN
lastY=1+len(YE)
y.cell(lastY+1,1,"2006년은 11월 27일 시작, 2026년은 11월 27일 평가. 연간 수익률은 입금 효과를 뺀 시간가중 수익률.").font=GRAY
y.column_dimensions["A"].width=8; y.column_dimensions["B"].width=12
for j in range(3,16): y.column_dimensions[CL(j)].width=17
y.row_dimensions[1].height=48; y.freeze_panes="D2"
ch=LineChart(); ch.title="연말 평가금액(원)"; ch.height=10; ch.width=24; ch.roundedCorners=False
for col in range(3,8): ch.add_data(Reference(y,min_col=col,min_row=1,max_row=lastY),titles_from_data=True)
ch.set_categories(Reference(y,min_col=1,min_row=2,max_row=lastY)); ch.legend.position="b"; ch.legend.overlay=False; ch.title.overlay=False
ch.x_axis.delete=False; ch.y_axis.delete=False; ch.y_axis.number_format='#,##0'
y.add_chart(ch,f"A{lastY+3}")
wb.save("매년1천만원_추가투자_비교.xlsx"); print("ok")
