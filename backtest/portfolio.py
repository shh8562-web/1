"""포트폴리오 시뮬레이션: 시장별, 동시 최대 5종목 × 자본 20%씩, 신호 다수 시 RSI(2) 낮은 순 대신 단순 종목명순(보수적). 청산=종가>MA5 or 3일."""
import pandas as pd, numpy as np
T = pd.read_pickle("trades_ma5exit.pkl")
SLOTS=5
def sim(tr):
    tr = tr.sort_values(["entry","tk"]); eq=1.0; open_=[]; curve={}
    days = sorted(set(tr.entry)|set(tr.exit))
    by_entry = {d:g for d,g in tr.groupby("entry")}
    for d in days:
        for pos in [p for p in open_ if p[0]==d]:
            eq += pos[1]*pos[2]; open_.remove(pos)
        if d in by_entry:
            held={p[3] for p in open_}
            for _,t in by_entry[d].iterrows():
                if len(open_)>=SLOTS: break
                if t.tk in held: continue
                open_.append((t.exit, eq/SLOTS, t.r, t.tk))
        curve[d]=eq
    s=pd.Series(curve); yrs=(s.index[-1]-s.index[0]).days/365.25
    return s, dict(최종배수=round(s.iloc[-1],2), CAGR=f"{(s.iloc[-1]**(1/yrs)-1)*100:.1f}%", MDD=f"{((s/s.cummax())-1).min()*100:.1f}%")
out=[]
for name in [n for n in T.name.unique() if not n.startswith("(")]:
    for m in ("KR","US"):
        _,r = sim(T[(T.name==name)&(T.mkt==m)]); out.append(dict(전략=name, 시장=m, **r))
# 벤치마크: 유니버스 동일가중 보유
from backtest import D, START
for m in ("KR","US"):
    px = pd.concat({p.stem: pd.read_csv(p,index_col=0,parse_dates=True).close for p in D.glob(f"{m}_*.csv")},axis=1).loc[START:]
    b=(px.pct_change().mean(axis=1).fillna(0)+1).cumprod(); yrs=(b.index[-1]-b.index[0]).days/365.25
    out.append(dict(전략="(벤치마크) 40종목 동일가중 보유",시장=m,최종배수=round(b.iloc[-1],2),CAGR=f"{(b.iloc[-1]**(1/yrs)-1)*100:.1f}%",MDD=f"{((b/b.cummax())-1).min()*100:.1f}%"))
R=pd.DataFrame(out); print(R.to_string(index=False)); R.to_csv("results_portfolio.csv",index=False)
