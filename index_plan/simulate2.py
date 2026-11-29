"""단타 포함 정리 + S&P500(SPY) 매년 1월 매수 비교 (2007-01 ~ 2026-11, 매년 1월 첫 거래일 1,000만 원)
추세: 코스피 종가 > 40일선이면 보유(종가 체결). OFF 기간 단타:
  B(실행 가능): 전날 S&P500 ≤ -1.5% → KODEX 200 시가(장 시작 동시호가) 매수 → 종가(장 마감 동시호가) 매도
  A+B(참고, A는 시가를 알아야 해서 실제 재현 불가): 기존 정의
정수 주식, 수수료 편도 0.025%. 레버리지 상장 전 레버리지 몫은 KODEX 200."""
import pandas as pd, numpy as np, pathlib, sys
sys.path.insert(0,"/home/user/1/backtest3")
import warnings; warnings.filterwarnings("ignore")
from us_kospi import build
D=pathlib.Path("/home/user/1/backtest3/data"); FEE=0.00025; DEP=10_000_000
ld=lambda s: pd.read_csv(D/f"{s}.csv",index_col=0,parse_dates=True).sort_index()
k=ld("KOSPI").close; E=ld("069500"); L=ld("122630"); L=L[L.open>0]; LST=L.index[0]
X=build(); idx=X.loc["2007-01-02":].index
ON=(k>k.rolling(40).mean()).reindex(idx)
yr=pd.Series(idx.year,index=idx); DEPDAY=((idx.month==1)&(yr!=yr.shift())).values
SP=X.SP.reindex(idx); gap=X.e_gap.reindex(idx)
SIG={"없음":pd.Series(False,index=idx),"B":SP<=-1.5,"A+B":(((X.e_gap-0.51*X.SP)>=1.0)|((X.SP<=-1)&(X.e_gap<0))).reindex(idx)}
def simulate(lev_w, timing=True, dt="없음", dt_lev=False):
    cash=0.0; s2=0; sl=0; s2L=0; held=False; vals=[]; ntr=0
    for i,d in enumerate(idx):
        o2,c2=E.open.loc[d],E.close.loc[d]; listed=d>=LST; cl=L.close.loc[d] if listed else None; ol=L.open.loc[d] if listed else None
        dep=DEP if DEPDAY[i] else 0
        if d==LST and s2L>0:
            pr=s2L*c2*(1-FEE); s2L=0; q=int(pr//(cl*(1+FEE))); sl+=q; cash+=pr-q*cl*(1+FEE)
        want=ON.loc[d] if timing else True
        # OFF 상태로 시작한 날: 단타 (어제 OFF였고 현금 보유 중일 때만)
        if timing and not held and SIG[dt].loc[d] and cash>0:
            if dt_lev and listed: q=int(cash//(ol*(1+FEE))); cash+=q*cl*(1-FEE)-q*ol*(1+FEE)
            else: q=int(cash//(o2*(1+FEE))); cash+=q*c2*(1-FEE)-q*o2*(1+FEE)
            ntr+=1
        cash+=dep
        if want:
            if (not held) or dep:
                a_l=cash*lev_w
                if listed: q=int(a_l//(cl*(1+FEE))); sl+=q; cash-=q*cl*(1+FEE)
                else: q=int(a_l//(c2*(1+FEE))); s2L+=q; cash-=q*c2*(1+FEE)
                q=int(cash//(c2*(1+FEE))); s2+=q; cash-=q*c2*(1+FEE)
            held=True
        else:
            if s2+s2L: cash+=(s2+s2L)*c2*(1-FEE); s2=s2L=0
            if sl: cash+=sl*cl*(1-FEE); sl=0
            held=False
        vals.append(cash+(s2+s2L)*c2+(sl*cl if listed else 0))
    return pd.Series(vals,index=idx), ntr
def spy_hold():
    spy=ld("SPY").close; fx=ld("USDKRW").close
    usd=0.0; sh=0; vals=[]
    for i,d in enumerate(idx):
        p=spy.loc[:d].iloc[-1]; f=fx.loc[:d].iloc[-1]
        if DEPDAY[i]:
            usd+=DEP/f; q=int(usd//(p*(1+FEE))); sh+=q; usd-=q*p*(1+FEE)
        vals.append((usd+sh*p)*f)
    return pd.Series(vals,index=idx)
if __name__=="__main__":
    C={}
    for nm,w in (("추천 50:50",0.5),("안정 KODEX200",0.0),("공격 레버리지",1.0)):
        C[f"{nm} (단타 없음)"]=simulate(w)[0]
        C[f"{nm} + 단타 B"],n=simulate(w,dt="B")
        C[f"{nm} + 단타 B(레버리지로)"]=simulate(w,dt="B",dt_lev=True)[0]
        C[f"{nm} + 단타 A+B (참고·재현 불가)"]=simulate(w,dt="A+B")[0]
    C["KODEX 200 그냥 보유"]=simulate(0.0,timing=False)[0]
    C["레버리지 그냥 보유"]=simulate(1.0,timing=False)[0]
    C["S&P500(SPY) 매년 1월 매수·보유, 원화 기준"]=spy_hold()
    dep=pd.Series(np.where(DEPDAY,DEP,0),index=idx)
    rows=[]
    for nm,V in C.items():
        r=(V-dep)/V.shift()-1; r.iloc[0]=0; tw=(1+r).cumprod(); yrs=(idx[-1]-idx[0]).days/365.25
        yrr=(1+r).groupby(r.index.year).prod()-1
        rows.append(dict(전략=nm,최종=round(V.iloc[-1]/1e8,2),연수익률=round((tw.iloc[-1]**(1/yrs)-1)*100,1),최대낙폭=round(((tw/tw.cummax())-1).min()*100,1),최악연도=round(yrr.min()*100,1),손실연도=int((yrr<0).sum())))
    T=pd.DataFrame(rows).set_index("전략"); pd.set_option("display.width",250); print(T.to_string())
    YE=idx.to_series().groupby(idx.year).last()
    Y=pd.DataFrame({nm:V.reindex(YE.values).values for nm,V in C.items()},index=YE.index); Y.insert(0,"누적원금",dep.cumsum().reindex(YE.values).values)
    pd.to_pickle((C,dep,T,Y),"sim2.pkl"); T.to_csv("compare_with_daytrade_spy.csv",encoding="utf-8-sig")
    print("단타 B 연평균 발생(OFF 기간):", round(simulate(0.5,dt="B")[1]/20,1),"회")
