"""리밸런싱 날에만 목표 비중으로 맞추고, 그 외 날은 비중이 가격에 따라 자연 변동(drift)하는 정확한 엔진."""
import numpy as np, pandas as pd
from engine import START
def run(T, R, cost, rebal=None, start=START):
    """T: 목표비중 DF, rebal: bool Series(True인 날 T로 리밸런싱). None이면 T의 종목 구성이 바뀌는 날 리밸런싱."""
    T = T.loc[start:].fillna(0.0); R = R.reindex(T.index).fillna(0.0)
    t, r = T.values, R.values; n, m = t.shape
    if rebal is None:
        mem = t > 0; rb = np.r_[True, (mem[1:] != mem[:-1]).any(axis=1)]
    else: rb = rebal.reindex(T.index).fillna(False).values
    w = np.zeros(m); out = np.zeros(n); W = np.zeros((n,m))
    for i in range(n):
        g = (w * r[i]).sum()                       # 오늘 수익 (어제 종가 비중 기준)
        w = w*(1+r[i]) / (1+g) if (1+g)!=0 else w  # drift
        if rb[i]:
            turn = np.abs(t[i]-w).sum(); w = t[i].copy()
        else: turn = 0.0
        out[i] = g - turn*cost/2; W[i]=w
    return pd.Series(out, index=T.index), pd.DataFrame(W, index=T.index, columns=T.columns)
