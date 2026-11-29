"""실매매 시뮬레이션(정수 주식, 수수료 편도 0.025%, 매년 1월 첫 거래일 1,000만 원 입금, 2007-01-02 시작)
판단: 코스피 종가 > 40일 이동평균이면 ON. 매매는 판단한 날 종가(종가 동시호가).
레버리지 상장(2010-02-22) 전에는 레버리지 몫도 KODEX 200으로 보유하다가 상장일 종가에 레버리지로 교체."""
import pandas as pd, numpy as np, pathlib
D=pathlib.Path("/home/user/1/backtest3/data"); FEE=0.00025; DEPOSIT=10_000_000
ld=lambda s: pd.read_csv(D/f"{s}.csv",index_col=0,parse_dates=True).sort_index()
k=ld("KOSPI").close; E=ld("069500").close; L=ld("122630"); L=L[L.open>0].close; LST=L.index[0]
idx=E.loc["2007-01-02":"2026-11-27"].index.intersection(k.index)
ma40=k.rolling(40).mean()
ON=(k>ma40).reindex(idx)
yr=pd.Series(idx.year,index=idx); DEPDAY=(idx.month==1)&(yr!=yr.shift()).values
def simulate(lev_w, timing=True, log=False):
    cash=0.0; s2=0; sl=0; s2L=0   # s2L: 레버리지 몫으로 들고 있는 KODEX200(상장 전)
    trades=[]; rows=[]
    def buy(d,item,amount,px):
        q=int(amount//(px*(1+FEE)))
        if q>0 and log: trades.append(dict(날짜=d,구분="매수",종목=item,가격=px,수량=q))
        return q, q*px*(1+FEE)
    def sell(d,item,q,px):
        if q>0 and log: trades.append(dict(날짜=d,구분="매도",종목=item,가격=px,수량=q))
        return q*px*(1-FEE)
    held=False
    for d in idx:
        p2=E.loc[d]; listed=d>=LST; pl=L.loc[d] if listed else None
        # 상장일: 레버리지 몫 KODEX200 → 레버리지
        if d==LST and s2L>0:
            proceeds=sell(d,"KODEX 200(레버리지 몫 전환)",s2L,p2); s2L=0
            q,c=buy(d,"KODEX 레버리지",proceeds,pl); sl+=q; cash+=proceeds-c
        dep=DEPOSIT if DEPDAY[idx.get_loc(d)] else 0
        if dep and log: trades.append(dict(날짜=d,구분="입금",종목="현금",가격=None,수량=None,금액=dep))
        cash+=dep
        want=ON.loc[d] if timing else True
        if want:
            # 보유 중 아니면 전액, 보유 중이면 새 현금(입금·전환 대금)만 비중대로 매수
            amt=cash
            if (not held) or dep or (d==LST):
                a_l=amt*lev_w; a_2=amt-a_l
                if listed:
                    q,c=buy(d,"KODEX 레버리지",a_l,pl); sl+=q; cash-=c
                else:
                    q,c=buy(d,"KODEX 200(레버리지 몫)",a_l,p2); s2L+=q; cash-=c
                q,c=buy(d,"KODEX 200",a_2,p2); s2+=q; cash-=c
            held=True
        else:
            if s2>0: cash+=sell(d,"KODEX 200",s2,p2); s2=0
            if s2L>0: cash+=sell(d,"KODEX 200(레버리지 몫)",s2L,p2); s2L=0
            if sl>0: cash+=sell(d,"KODEX 레버리지",sl,pl); sl=0
            held=False
        val=cash+(s2+s2L)*p2+(sl*pl if listed else 0)
        rows.append(dict(날짜=d,현금=cash,KODEX200주식=s2+s2L,레버리지주식=sl,KODEX200가격=p2,레버리지가격=pl,평가금액=val,상태=("보유" if (s2+s2L+sl)>0 else "현금")))
    return pd.DataFrame(rows).set_index("날짜"), pd.DataFrame(trades)
if __name__=="__main__":
    C={"추천: 40일선 + KODEX200 50%·레버리지 50%":(0.5,True),"안정: 40일선 + KODEX200 100%":(0.0,True),"공격: 40일선 + 레버리지 100%":(1.0,True),
       "KODEX200 그냥 보유":(0.0,False),"레버리지 그냥 보유":(1.0,False)}
    out={}; logs={}
    dep=pd.Series(np.where(DEPDAY,DEPOSIT,0),index=idx)
    for nm,(w,t) in C.items():
        V,T=simulate(w,t,log=True); out[nm]=V; logs[nm]=T
    pd.to_pickle((out,logs,dep),"sim.pkl")
    YE=idx.to_series().groupby(idx.year).last()
    tab=pd.DataFrame({"누적원금":dep.cumsum().reindex(YE.values).values},index=YE.index)
    for nm,V in out.items(): tab[nm]=V.평가금액.reindex(YE.values).values
    pd.set_option("display.width",250); print((tab/1e4).round(0).astype(int).to_string())
    def xirr(V):
        f=-dep[dep>0].copy(); f.loc[idx[-1]]=f.get(idx[-1],0)+V.평가금액.iloc[-1]
        t=np.array([(d-f.index[0]).days/365.25 for d in f.index]); lo,hi=-0.9,2
        for _ in range(200):
            m=(lo+hi)/2; lo,hi=(m,hi) if (f.values/(1+m)**t).sum()>0 else (lo,m)
        return m*100
    for nm,V in out.items():
        # 입금 효과를 뺀 시간가중 수익률 지수
        v=V.평가금액; d=dep; r=(v-d)/v.shift()-1; r.iloc[0]=0; tw=(1+r).cumprod(); mdd=((tw/tw.cummax())-1).min()*100
        yrr=(1+r).groupby(r.index.year).prod()-1
        print(f"{nm}: 최종 {v.iloc[-1]:,.0f} | 실제 연수익률(XIRR) {xirr(V):.2f}% | 전략 연수익률 {(tw.iloc[-1]**(1/((idx[-1]-idx[0]).days/365.25))-1)*100:.2f}% | MDD {mdd:.1f}% | 손실연도 {int((yrr<0).sum())} | 최악 {yrr.min()*100:.1f}% | 매수횟수 {int((logs[nm].구분=='매수').sum()) if len(logs[nm]) else 0}")
