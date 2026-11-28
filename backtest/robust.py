"""강건성 검증: (1) 4개 구간(KR/US × 학습/검증) 모두 기준 대비 초과수익 (2) 진입 방식(당일 종가 vs 익일 시가) (3) 보유기간 1~3일"""
import pandas as pd, numpy as np, pathlib
from indicators import features, signals
from backtest import COST, START, SPLIT, D
CANDS = {
 "A. 상승추세 눌림목: MA20>MA60 + RSI(2)<5 + IBS<0.2": ["추세: MA20>MA60","역추세: RSI(2)<5","역추세: IBS<0.2"],
 "B. 구름 위 + RSI(2)<5 + IBS<0.2": ["추세: 일목 구름 위","역추세: RSI(2)<5","역추세: IBS<0.2"],
 "C. ADX>25&+DI>-DI + IBS<0.2 + CMF>0": ["추세: ADX>25 & +DI>-DI","역추세: IBS<0.2","수급: CMF>0"],
 "D. MA20>MA60 + ConnorsRSI<15 + IBS<0.2": ["추세: MA20>MA60","역추세: ConnorsRSI<15","역추세: IBS<0.2"],
 "E. RSI(14)<30 단독": ["역추세: RSI(14)<30"],
 "F. 켈트너 하단 이탈 단독": ["역추세: 켈트너 하단 이탈"],
 "X. 20일 신고가 돌파(추세추종 대표)": ["돌파: 20일 신고가(돈치안)"],
 "X. MACD 골든크로스": ["돌파: MACD 골든크로스"],
 "(기준) 매일 매수": [],
}
rows=[]; trades={k:[] for k in CANDS}
for p in sorted(D.glob("*.csv")):
    mkt=p.stem[:2]; df=pd.read_csv(p,index_col=0,parse_dates=True).sort_index(); df=df[df.volume>0]
    f=features(df); S={k:v[1] for k,v in signals(f).items()}
    c,o=df.close,df.open; ma5=f.ma5
    for name,conds in CANDS.items():
        m = pd.Series(True,index=df.index)
        for cd in conds: m &= S[cd]
        m = m.loc[START:]
        for mode in ("close","open"):
            for h in (1,2,3):
                ent = c if mode=="close" else o.shift(-1)
                ex = c.shift(-h) if mode=="close" else c.shift(-h)
                r = (ex/ent-1-COST[mkt]).loc[START:][m].dropna()
                rows.append(pd.DataFrame({"r":r,"mkt":mkt,"name":name,"mode":mode,"h":h,"per":np.where(r.index<SPLIT,"train","test")}))
        # 실전형 청산: 당일 종가 진입, 종가>MA5 이면 청산, 최대 3일
        idx = np.where(m.reindex(df.index,fill_value=False).values)[0]; cv=c.values; mv=ma5.values
        for i in idx:
            for j in range(1,4):
                if i+j>=len(cv): break
                if cv[i+j]>mv[i+j] or j==3:
                    trades[name].append((df.index[i], df.index[i+j], mkt, p.stem, cv[i+j]/cv[i]-1-COST[mkt], j)); break
R=pd.concat(rows)
g=R.groupby(["name","mode","h","mkt","per"]).r.agg(N="size",avg=lambda x:x.mean()*100,win=lambda x:(x>0).mean()*100).reset_index()
g.to_csv("results_robust.csv",index=False,float_format="%.3f")
pv=g[g.h==2].pivot_table(index=["name","mode"],columns=["mkt","per"],values="avg").round(2)
pd.set_option("display.width",250); print("보유 2일, 평균 순수익률(%) — 비용 차감 후\n",pv)
pw=g[(g.h==2)&(g["mode"]=="close")].pivot_table(index="name",columns=["mkt","per"],values=["win","N"]).round(1); print(pw)
T=pd.DataFrame([t+(k,) for k,v in trades.items() for t in v],columns=["entry","exit","mkt","tk","r","days","name"]); T.to_pickle("trades_ma5exit.pkl")
T["per"]=np.where(T.entry<SPLIT,"train","test")
print("\n[실전형 청산: 종가매수 → 종가가 MA5 위로 올라오면 매도, 최대 3일]")
print(T.groupby(["name","mkt","per"]).agg(N=("r","size"),avg=("r",lambda x:x.mean()*100),win=("r",lambda x:(x>0).mean()*100),days=("days","mean")).round(2).unstack(["mkt","per"]).to_string())
