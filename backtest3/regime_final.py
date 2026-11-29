import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
import regime_mix as R
from regime_mix import stats, k, P, idx, X, on, sig, r200, i200, rlev, ilev, FEE, LST, up120, vol, volmed
def run(wlev, slip=0.0, daytrade=True):
    wl=pd.Series(np.where(on,wlev,0.0),index=idx).astype(float); w2=pd.Series(np.where(on,1-wl,0.0),index=idx)
    dt=np.where((~on)&sig, i200-2*FEE-slip, 0.0) if daytrade else 0.0
    cost=(wl.diff().abs().fillna(0)+w2.diff().abs().fillna(0))*FEE
    r=pd.Series(np.where(on, w2*r200+wl*rlev, dt),index=idx)-cost
    nx=idx[idx.get_loc(LST)+1]
    if on.loc[nx]: r.loc[LST]-=2*FEE*wl.loc[nx]
    r.iloc[0]=0; return r
M6=(up120&(vol<volmed)).astype(float)
C={"안정형: 40일선 + KODEX 200":0.0, "균형형: 40일선 + (120일선 위 & 변동성 낮음 → 레버리지)":M6, "공격형: 40일선 + 전부 레버리지":1.0}
rows=[]
for nm,w in C.items():
    for slip,dtn in ((0.0,"단타 O(시가 정확 체결)"),(0.001,"단타 O(+0.1% 불리 체결)"),(0.002,"단타 O(+0.2% 불리 체결)"),(0.0,"단타 X(추세만)")):
        r=run(w,slip,daytrade=not dtn.startswith("단타 X"))
        a=stats(r); b=stats(r,"2010-03-01"); c1=stats(r,"2010-03-01","2018-06-30"); c2=stats(r,"2018-07-01")
        rows.append(dict(전략=nm,단타=dtn,**{"20년 CAGR":round(a[0],1),"20년 MDD":round(a[1],1),"2010~ CAGR":round(b[0],1),"2010~ MDD":round(b[1],1),"Calmar(2010~)":round(b[2],2),"전반":round(c1[0],1),"후반":round(c2[0],1)}))
T=pd.DataFrame(rows); pd.set_option("display.width",250); print(T.to_string(index=False)); T.to_csv("regime_final.csv",index=False,encoding="utf-8-sig")
# 매년 1월 1천만 원 추가 입금 시 최종 금액 (단타 +0.1% 불리 체결 가정)
dep=pd.Series(0.0,index=idx); yr=pd.Series(idx.year,index=idx); fj=(idx.month==1)&(yr!=yr.shift()); dep.iloc[0]=1e7; dep[fj]=1e7
print("\n[매년 1월 1,000만 원 추가, 원금 %s원, 단타 0.1%% 불리 체결]"%f"{dep.sum():,.0f}")
for nm,w in C.items():
    r=run(w,0.001); V=0.0
    for rr,d in zip(r,dep): V=V*(1+rr)+d
    print(f"  {nm}: 최종 {V:,.0f}원 ({V/dep.sum():.1f}배)")
r=r200.copy(); r.iloc[0]=0; V=0.0
for rr,d in zip(r,dep): V=V*(1+rr)+d
print(f"  (비교) KODEX 200 그냥 보유: 최종 {V:,.0f}원")
# 연도별 수익률
Y={}
for nm,w in C.items():
    r=run(w,0.001); Y[nm.split(":")[0]]=((1+r).groupby(r.index.year).prod()-1)*100
Y["KODEX200 보유"]=((1+r200).groupby(r200.index.year).prod()-1)*100
print(pd.DataFrame(Y).round(1).T.to_string())
