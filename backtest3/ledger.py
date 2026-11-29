"""천만 원으로 2006-11-27부터 '40일선 추세 + OFF 구간 미국 연계 단타(A·B)' 실매매 시뮬레이션 (KODEX 200 정수 주식, 편도 수수료 0.025%)"""
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from us_kospi import build
FEE=0.00025; CAP=10_000_000
X=build(); k=pd.read_csv("data/KOSPI.csv",index_col=0,parse_dates=True).close; ma=k.rolling(40).mean()
X["k_close"]=k.reindex(X.index); X["ma40"]=ma.reindex(X.index)
on=(k>ma).reindex(X.index).shift().fillna(False).astype(bool)   # 전일 종가 기준 보유 상태
exp=0.51*X.SP; A=(X.e_gap-exp)>=1.0; B=(X.SP<=-1)&(X.e_gap<0)
dates=X.index; trades=[]; i=0; n=len(dates)
prevk=k.shift().reindex(X.index); prevma=ma.shift().reindex(X.index)
while i<n:
    d=dates[i]
    if on.iloc[i]:
        # 추세 보유 시작: 전일 종가 매수 (신호일 종가)
        j=i
        while j+1<n and on.iloc[j+1]: j+=1
        sig_day=X.index[i-1] if i>0 else pd.Timestamp("2006-11-24")
        open_end = (j==n-1) and on.iloc[j]
        trades.append(dict(구분="추세 보유(40일선)", 매수일=sig_day, 매수시점="종가", 매수가=X.e_prev.iloc[i],
            매도일=(dates[j] if not open_end else dates[j]), 매도시점=("종가" if not open_end else "보유 중(평가)"), 매도가=X.e_close.iloc[j],
            근거=f"코스피 {prevk.iloc[i]:,.2f} > 40일선 {prevma.iloc[i]:,.2f}", 청산근거=("보유 중" if open_end else f"코스피 {X.k_close.iloc[j]:,.2f} < 40일선 {X.ma40.iloc[j]:,.2f}")))
        i=j+1; continue
    if A.iloc[i] or B.iloc[i]:
        typ="단타 A(강한 출발)" if A.iloc[i] else "단타 B(미국 급락·갭하락)"
        why=(f"갭 {X.e_gap.iloc[i]:+.2f}% ≥ 기대 {exp.iloc[i]:+.2f}% + 1%p (S&P {X.SP.iloc[i]:+.2f}%)" if A.iloc[i]
             else f"S&P {X.SP.iloc[i]:+.2f}% ≤ -1%, 갭 {X.e_gap.iloc[i]:+.2f}%")
        trades.append(dict(구분=typ, 매수일=d, 매수시점="시가", 매수가=X.e_open.iloc[i], 매도일=d, 매도시점="종가", 매도가=X.e_close.iloc[i], 근거=why, 청산근거="당일 종가 매도"))
    i+=1
T=pd.DataFrame(trades)
# 잔고 계산 (검증용, 엑셀은 수식으로 재계산)
bal=CAP; rows=[]
for _,t in T.iterrows():
    q=int(bal//(t.매수가*(1+FEE))); cost=q*t.매수가*(1+FEE); cash=bal-cost; proceeds=q*t.매도가*(1-FEE); after=cash+proceeds
    rows.append((bal,q,cash,after)); bal=after
T[["매수전잔고","수량","남은현금","매도후잔고"]]=pd.DataFrame(rows,index=T.index)
T["보유일수"]=[len(X.loc[a:b]) - (1 if s=="종가" and a!=b else 0) for a,b,s in zip(T.매수일,T.매도일,T.매수시점)]
T.to_pickle("ledger.pkl")
print(len(T), T.구분.value_counts().to_dict()); print("최종", round(bal), "배수", round(bal/CAP,2), "CAGR", round(((bal/CAP)**(1/20)-1)*100,2))
print(T.head(5).to_string()); print(T.tail(3).to_string())
