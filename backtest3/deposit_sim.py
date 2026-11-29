"""매년 1월 1,000만 원 추가 입금: 전략(KODEX 200 / KODEX 레버리지) vs 그냥 보유(KODEX 200 / 레버리지)"""
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from us_kospi import build
FEE=0.00025
X=build(); ld=lambda s: pd.read_csv(f"data/{s}.csv",index_col=0,parse_dates=True).sort_index()
k=ld("KOSPI").close; ma=k.rolling(40).mean()
on=(k>ma).reindex(X.index).shift().fillna(False).astype(bool)
r200=(X.e_close/X.e_prev-1).fillna(0); i200=X.e_intra/100
# 레버리지: 상장(2010-02-22) 전에는 KODEX 200에 투자, 상장일 종가에 보유분을 전부 레버리지로 전환
L=ld("122630"); L=L[L.open>0]; start=L.index[0]
lr_act=(L.close/L.close.shift()-1).reindex(X.index); li_act=(L.close/L.open-1).reindex(X.index)
act=(X.index>start)
rlev=pd.Series(np.where(act,lr_act,r200),index=X.index).fillna(0); ilev=pd.Series(np.where(act,li_act,i200),index=X.index).fillna(0)
SWITCH=start
sig=((X.e_gap-0.51*X.SP)>=1.0)|((X.SP<=-1)&(X.e_gap<0))
sw=(on!=on.shift()).fillna(False).astype(float)*FEE   # 추세 전환 시 편도 수수료
def strat(rh,ri):
    dt=np.where(sig,ri-2*FEE,0.0)
    return pd.Series(np.where(on,rh,dt),index=X.index)-sw
sl=strat(rlev,ilev); hl=rlev.copy()
nxt=X.index[X.index.get_loc(SWITCH)+1]
if on.loc[nxt]: sl.loc[SWITCH]-=2*FEE      # 전환일 종가: KODEX 200 매도 + 레버리지 매수 수수료
hl.loc[SWITCH]-=2*FEE
R=pd.DataFrame({"전략_KODEX200":strat(r200,i200),"전략_레버리지":sl,"보유_KODEX200":r200,"보유_레버리지":hl})
R.iloc[0]=0.0  # 시작일(입금일) 수익 없음
ON=pd.DataFrame({"전략_KODEX200":on,"전략_레버리지":on,"보유_KODEX200":True,"보유_레버리지":True},index=X.index)
yrs=X.index.year; dep=pd.Series(yrs,index=X.index); first_jan=(X.index.month==1)&(dep!=dep.shift())
DEP=pd.Series(0.0,index=X.index); DEP.iloc[0]=10_000_000; DEP[first_jan]=10_000_000
R.to_pickle("dep_returns.pkl"); ON.to_pickle("dep_on.pkl"); DEP.to_pickle("dep_flows.pkl")
def run(col):
    V=0.0; vals=[]
    for d,r,dp,o in zip(X.index,R[col],DEP,ON[col]):
        V=V*(1+r)+dp*(1-(FEE if o else 0)); vals.append(V)
    return pd.Series(vals,index=X.index)
V=pd.DataFrame({c:run(c) for c in R})
def xirr(flows):
    t=np.array([(d-flows.index[0]).days/365.25 for d in flows.index]); f=flows.values
    lo,hi=-0.9,2.0
    for _ in range(200):
        m=(lo+hi)/2; npv=(f/(1+m)**t).sum()
        lo,hi=(m,hi) if npv>0 else (lo,m)
    return m
print("총 원금:",f"{DEP.sum():,.0f}")
for c in V:
    fl=-DEP[DEP>0].copy(); fl.loc[X.index[-1]]=fl.get(X.index[-1],0)+V[c].iloc[-1]
    v=V[c]; peak=v.cummax()
    # 입금 효과 제거한 낙폭: 시간가중 수익률 지수 기준
    tw=(1+R[c]).cumprod(); mdd=((tw/tw.cummax())-1).min()
    print(f"{c}: 최종 {v.iloc[-1]:,.0f} | 수익금 {v.iloc[-1]-DEP.sum():,.0f} | 금액가중수익률(XIRR) {xirr(fl)*100:.2f}% | 시간가중 CAGR {((tw.iloc[-1])**(1/20)-1)*100:.2f}% | MDD {mdd*100:.1f}%")
YE=V.groupby(V.index.year).tail(1); P=DEP.cumsum().reindex(YE.index)
out=YE.copy(); out.insert(0,"누적원금",P.values); out.index=out.index.year
pd.set_option("display.width",250); print((out/1e4).round(0).astype(int).to_string())
V.to_pickle("dep_values.pkl")
