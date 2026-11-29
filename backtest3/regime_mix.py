"""시장 국면별 KODEX 200 / KODEX 레버리지 혼용 전략 비교
- 모든 판단은 전일 종가까지의 코스피 정보로 하고, 그날 종가→종가 수익을 받음(=신호일 종가 체결).
- 레버리지 상장(2010-02-22) 전에는 레버리지 비중도 KODEX 200으로 투자(사용자 가정), 상장일 종가에 전환.
- 추세 OFF(코스피<40일선) 기간: 미국 연계 단타 A·B (시가 매수→종가 매도).
- 비용: 편도 0.025% × 비중 변화량."""
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from us_kospi import build
FEE=0.00025
X=build(); ld=lambda s: pd.read_csv(f"data/{s}.csv",index_col=0,parse_dates=True).sort_index()
k=ld("KOSPI").close; idx=X.index
L=ld("122630"); L=L[L.open>0]; LST=L.index[0]
r200=(X.e_close/X.e_prev-1).fillna(0); i200=X.e_intra/100
act=idx>LST
rlev=pd.Series(np.where(act,(L.close/L.close.shift()-1).reindex(idx),r200),index=idx).fillna(0)
ilev=pd.Series(np.where(act,(L.close/L.open-1).reindex(idx),i200),index=idx).fillna(0)
P=lambda s: s.reindex(idx).shift()     # 전일 종가 기준 정보
ma=lambda n: k.rolling(n).mean()
on=P(k>ma(40)).fillna(False).astype(bool)
up120=P(k>ma(120)).fillna(False).astype(bool); up200=P(k>ma(200)).fillna(False).astype(bool); up20=P(k>ma(20)).fillna(False).astype(bool)
vol=P(k.pct_change().rolling(20).std()*np.sqrt(252)); volmed=P((k.pct_change().rolling(20).std()*np.sqrt(252)).rolling(250).median())
slope=P(ma(40)>ma(40).shift(20)).fillna(False).astype(bool)
sig=((X.e_gap-0.51*X.SP)>=1.0)|((X.SP<=-1)&(X.e_gap<0))
def run(wlev, dt_inst="200"):
    """wlev: ON일 때 레버리지 비중(0~1), 나머지는 KODEX 200. OFF일 때 0."""
    wl=pd.Series(np.where(on,wlev,0.0),index=idx).astype(float); w2=pd.Series(np.where(on,1-wl,0.0),index=idx)
    ri=ilev if dt_inst=="lev" else i200
    dt=np.where((~on)&sig, ri-2*FEE, 0.0)
    cost=(wl.diff().abs().fillna(0)+w2.diff().abs().fillna(0))*FEE
    r=w2.shift().fillna(0)*0  # placeholder
    r=pd.Series(np.where(on, w2*r200+wl*rlev, dt),index=idx)-cost
    # 상장일 전환 비용
    if on.loc[idx[idx.get_loc(LST)+1]]:
        r.loc[LST]-=2*FEE*wl.loc[idx[idx.get_loc(LST)+1]]
    r.iloc[0]=0
    return r, wl
def stats(r,a=None,b=None):
    x=r.loc[a:b]; e=(1+x).cumprod(); y=(x.index[-1]-x.index[0]).days/365.25
    cagr=(e.iloc[-1]**(1/y)-1)*100; mdd=((e/e.cummax())-1).min()*100
    return cagr, mdd, cagr/abs(mdd) if mdd<0 else np.nan, x.mean()/x.std()*np.sqrt(252)
def ve(v): return v.fillna(0).astype(float)
S={
 "A0 40일선, 전부 KODEX 200": run(0.0),
 "A1 40일선, 전부 레버리지(단타도 레버리지)": run(1.0,"lev"),
 "A2 40일선, 전부 레버리지(단타는 KODEX 200)": run(1.0),
 "M1 ON & 120일선 위 → 레버리지, 아니면 200": run(up120.astype(float)),
 "M2 ON & 200일선 위 → 레버리지, 아니면 200": run(up200.astype(float)),
 "M3 ON & 변동성<20% → 레버리지, 아니면 200": run((vol<0.20).astype(float)),
 "M4 ON & 변동성<1년 중앙값 → 레버리지": run((vol<volmed).astype(float)),
 "M5 ON → 레버리지 50% + 200 50%": run(pd.Series(0.5,index=idx)),
 "M6 ON & 120일선 위 & 변동성<1년 중앙값 → 레버리지": run((up120&(vol<volmed)).astype(float)),
 "M7 ON & 40일선 상승 중 → 레버리지": run(slope.astype(float)),
 "M8 20·40·120일선 모두 위 → 레버리지": run((up20&up120).astype(float)),
 "M9 변동성 목표 20%: 노출 1~2배": run(ve(((0.20/vol).clip(1,2)-1))),
 "M10 변동성 목표 25%: 노출 1~2배": run(ve(((0.25/vol).clip(1,2)-1))),
 "M11 ON & 120일선 위 → 레버리지 50%+200 50%": run(up120.astype(float)*0.5),
}
rows=[]
PER={"20년(2006-11~)":(None,None),"레버리지 기간(2010-03~)":("2010-03-01",None),"전반(2010-03~2018-06)":("2010-03-01","2018-06-30"),"후반(2018-07~)":("2018-07-01",None)}
for nm,(r,wl) in S.items():
    row={"전략":nm}
    for p,(a,b) in PER.items():
        c,m,cal,sh=stats(r,a,b); row[f"{p} CAGR"]=round(c,1); row[f"{p} MDD"]=round(m,1)
        if p=="레버리지 기간(2010-03~)": row["Calmar"]=round(cal,2); row["샤프"]=round(sh,2)
    row["레버리지 평균비중"]=round(wl.loc["2010-03":].mean()*100,0)
    rows.append(row)
T=pd.DataFrame(rows).set_index("전략"); pd.set_option("display.width",300); pd.set_option("display.max_columns",30)
print(T.to_string()); T.to_csv("regime_mix.csv",encoding="utf-8-sig")
pd.to_pickle({k:v[0] for k,v in S.items()},"regime_returns.pkl"); pd.to_pickle({k:v[1] for k,v in S.items()},"regime_wlev.pkl")
