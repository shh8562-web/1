"""이벤트 기반 백테스트: t일 종가에 신호 → t+1일 시가 매수 → t+N일 종가 매도 (N=1,2,3)"""
import pandas as pd, numpy as np, pathlib, itertools, sys
from indicators import features, signals
D = pathlib.Path(__file__).parent/"data"
COST = {"KR":0.0025, "US":0.0005}       # 왕복 비용(수수료+세금+슬리피지)
START, SPLIT = "2016-11-25", "2022-01-01"  # 10년, 2016~2021 학습 / 2022~ 검증

def load():
    out = []
    for p in sorted(D.glob("*.csv")):
        mkt = p.stem[:2]; df = pd.read_csv(p, index_col=0, parse_dates=True).sort_index()
        df = df[df.volume>0]
        f = features(df); S = signals(f)
        fwd = {}
        o1 = df.open.shift(-1)
        for n in (1,2,3): fwd[n] = df.close.shift(-n)/o1 - 1 - COST[mkt]
        frame = pd.DataFrame({f"r{n}":fwd[n] for n in fwd})
        for k,(cat,s) in S.items(): frame[k] = s
        frame["mkt"], frame["tk"] = mkt, p.stem
        out.append(frame.loc[START:].dropna(subset=["r3"]))
    return pd.concat(out)

def stats(r):
    r = r.dropna(); n=len(r)
    if n<30: return None
    w, lo = r[r>0].sum(), -r[r<0].sum()
    return dict(N=n, avg=r.mean()*100, win=(r>0).mean()*100, pf=w/lo if lo>0 else np.inf, t=r.mean()/r.std()*np.sqrt(n))
