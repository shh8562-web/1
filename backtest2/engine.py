"""가중치 기반 포트폴리오 엔진.
- 모든 신호는 t일 종가까지의 정보로 계산하고, t일 종가에 체결한 비중 w_t가 t+1일 수익률을 받는다.
- 비용: 매매회전율 × 편도 비용. 코스피 왕복 0.25%, 코스닥 왕복 0.35%(슬리피지 반영), ETF/지수 왕복 0.05%.
"""
import numpy as np, pandas as pd, pathlib
D = pathlib.Path(__file__).parent/"data"
START, SPLIT = "2016-11-25", "2022-01-01"
COST = {"KOSPI":0.0025, "KOSDAQ":0.0035, "ETF":0.0005}

def load_market(mkt, uni="universe_all.csv"):
    U = pd.read_csv(D/uni, dtype={"code":str}); U = U[U.market==mkt]
    U = U[[ (D/f"{c}.csv").exists() for c in U.code ]]
    fr = {c: pd.read_csv(D/f"{c}.csv", index_col=0, parse_dates=True).sort_index() for c in U.code}
    idx = pd.read_csv(D/f"{mkt}.csv", index_col=0, parse_dates=True).sort_index()
    dates = idx.index
    P = {k: pd.DataFrame({c: f[k] for c,f in fr.items()}).reindex(dates) for k in ("open","high","low","close","volume")}
    # 거래정지(거래량 0) 날은 가격 보존, 수익률 0
    P["volume"] = P["volume"].fillna(0)
    return P, idx, dict(zip(U.code, U.name))

def run(W, R, cost, start=START):
    """W: 비중(행=날짜, 합<=1), R: 일간 수익률. 반환: 일간 순수익률 Series"""
    W = W.loc[start:].fillna(0); R = R.reindex(W.index).fillna(0)
    gross = (W.shift().fillna(0) * R).sum(axis=1)
    # 보유 비중의 자연 변동을 반영한 회전율
    drift = W.shift().fillna(0) * (1+R); drift = drift.div((1+gross), axis=0)
    turn = (W - drift).abs().sum(axis=1)
    return gross - turn*cost/2

def metrics(r, name=""):
    e = (1+r).cumprod(); yrs = len(r)/252
    def cagr(x): 
        if len(x)<20: return np.nan
        return ((1+x).prod()**(252/len(x))-1)*100
    tr, te = r[r.index<SPLIT], r[r.index>=SPLIT]
    m = e.resample("ME").last().pct_change().dropna()
    return dict(전략=name, 누적=(e.iloc[-1]-1)*100, CAGR=cagr(r), MDD=((e/e.cummax())-1).min()*100,
                샤프=r.mean()/r.std()*np.sqrt(252) if r.std()>0 else np.nan,
                학습CAGR=cagr(tr), 검증CAGR=cagr(te), 월승률=(m>0).mean()*100, 월평균=m.mean()*100,
                투자비중=np.nan)

def hold_positions(entry, exit_fn, max_days):
    """종목별 독립 포지션: entry(bool DF) 발생 시 진입, exit_fn(DF bool, 보유중 청산조건) 또는 max_days 경과 시 청산"""
    E = entry.fillna(False).values.astype(bool); X = exit_fn.fillna(False).values.astype(bool); n,m = E.shape
    pos = np.zeros((n,m), dtype=bool); held = np.zeros(m, dtype=int); inpos = np.zeros(m, dtype=bool)
    for i in range(n):
        # 청산(당일 종가)
        held[inpos] += 1
        out = inpos & (X[i] | (held>=max_days)); inpos[out]=False; held[out]=0
        new = (~inpos) & E[i] & ~out
        inpos[new]=True; held[new]=0
        pos[i]=inpos
    return pd.DataFrame(pos, index=entry.index, columns=entry.columns)

def slot_weights(pos, slots):
    n = pos.sum(axis=1)
    return pos.astype(float).div(np.maximum(n, slots), axis=0)
