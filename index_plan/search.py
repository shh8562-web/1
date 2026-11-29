"""지수 ETF만 사용(단타 없음): KODEX 200 / KODEX 레버리지 / 현금 국면 전략 탐색
- 판단: 전일 코스피 종가 기준(=신호일 종가 체결). 비용 편도 0.025% × 비중 변화.
- 레버리지 상장(2010-02-22) 전에는 레버리지 비중도 KODEX 200으로 투자."""
import pandas as pd, numpy as np, pathlib, itertools, warnings; warnings.filterwarnings("ignore")
D=pathlib.Path("/home/user/1/backtest3/data"); FEE=0.00025
ld=lambda s: pd.read_csv(D/f"{s}.csv",index_col=0,parse_dates=True).sort_index()
k=ld("KOSPI").close; e=ld("069500"); L=ld("122630"); L=L[L.open>0]; LST=L.index[0]
idx=e.loc["2006-01-01":"2026-11-27"].index.intersection(k.index)
r200=e.close.pct_change().reindex(idx).fillna(0)
rlev=pd.Series(np.where(idx>LST,L.close.pct_change().reindex(idx),r200),index=idx).fillna(0)
P=lambda s: s.reindex(idx).shift()
def above(n): return P(k>k.rolling(n).mean()).fillna(False).astype(bool)
vol=P(k.pct_change().rolling(20).std()*np.sqrt(252)); vmed=P((k.pct_change().rolling(20).std()*np.sqrt(252)).rolling(250).median())
S0="2007-01-02"
def run(wl, w2):
    wl=wl.astype(float); w2=w2.astype(float)
    r=w2*r200+wl*rlev-(wl.diff().abs().fillna(0)+w2.diff().abs().fillna(0))*FEE
    nx=idx[idx.get_loc(LST)+1]; r.loc[LST]-=2*FEE*wl.loc[nx]
    return r.loc[S0:]
def st(r,a=None,b=None):
    x=r.loc[a:b]; x=x.iloc[1:] if a is None else x; ev=(1+x).cumprod(); y=(x.index[-1]-x.index[0]).days/365.25
    c=(ev.iloc[-1]**(1/y)-1)*100; m=((ev/ev.cummax())-1).min()*100; return c,m
one=pd.Series(1.0,index=idx); zero=pd.Series(0.0,index=idx)
C={}
C["① KODEX 200 그냥 보유"]=(zero,one)
C["② 레버리지 그냥 보유"]=(one,zero)
for n in (20,40,60,120,200):
    a=above(n); C[f"③ {n}일선 위 KODEX 200, 아래 현금"]=(zero,a)
    C[f"④ {n}일선 위 레버리지, 아래 현금"]=(a,zero*0+0)
a40=above(40); a120=above(120); C["⑤ 40일선 위: 120일선 위&변동성 낮으면 레버리지, 아니면 KODEX200 / 아래 현금"]=((a40&a120&(vol<vmed)),(a40&~(a120&(vol<vmed))))
C["⑥ 40일선 위 레버리지 50%+KODEX200 50% / 아래 현금"]=(a40*0.5,a40*0.5)
# 3단계: a일선 위 → 레버리지, b일선 위(그 외) → KODEX 200, 아래 → 현금 / 또는 현금 대신 KODEX 200
for A,B in itertools.product((20,40,60,120),(60,120,200)):
    if A>=B: 
        pass
    aa=above(A); bb=above(B)
    C[f"⑦ {A}일선 위 레버리지 / 그 외 {B}일선 위 KODEX200 / 아래 현금"]=(aa, (~aa)&bb)
for A in (40,60,120,200):
    aa=above(A); C[f"⑧ {A}일선 위 레버리지 / 아래 KODEX 200(현금 없음)"]=(aa,~aa)
C["⑨ KODEX 200 50% 항상 + 레버리지 50%는 40일선 위일 때만"]=(a40*0.5, one*0.5)
rows=[]
for nm,(wl,w2) in C.items():
    r=run(pd.Series(wl,index=idx),pd.Series(w2,index=idx))
    a=st(r); b=st(r,"2010-03-01"); h1=st(r,"2007-01-02","2016-12-31"); h2=st(r,"2017-01-01")
    rows.append(dict(전략=nm,CAGR=round(a[0],1),MDD=round(a[1],1),Calmar=round(a[0]/abs(a[1]),2),**{"2010~CAGR":round(b[0],1),"2010~MDD":round(b[1],1),"07~16 CAGR":round(h1[0],1),"07~16 MDD":round(h1[1],1),"17~26 CAGR":round(h2[0],1),"17~26 MDD":round(h2[1],1)}))
T=pd.DataFrame(rows).set_index("전략").sort_values("Calmar",ascending=False)
pd.set_option("display.width",300); pd.set_option("display.max_colwidth",60); print(T.to_string()); T.to_csv("search.csv",encoding="utf-8-sig")
