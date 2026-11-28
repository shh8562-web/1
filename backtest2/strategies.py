"""코스피/코스닥 각각: 지수 타이밍 전략 + 종목 선택 전략 전수 비교"""
import numpy as np, pandas as pd, sys
from engine import load_market, metrics, hold_positions, slot_weights, COST, START, SPLIT, D
from engine2 import run
pd.set_option("display.width",250); pd.set_option("display.max_rows",200)

def rsi(c, n):
    d=c.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+up/dn.replace(0,np.nan))

def index_strats(I):
    c=I.close; r=c.pct_change(); S={}
    one=lambda m: m.to_frame("x")
    S["지수 매수후보유"] = c*0+1
    for n in (20,60,120,200): S[f"지수>MA{n} 보유, 아니면 현금"] = (c>c.rolling(n).mean()).astype(float)
    for a,b in ((5,20),(20,60),(50,200)): S[f"이평 {a}/{b} 정배열 보유"] = (c.rolling(a).mean()>c.rolling(b).mean()).astype(float)
    m=c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean(); S["MACD>시그널 보유"]=(m>m.ewm(span=9,adjust=False).mean()).astype(float)
    r2=rsi(c,2); ma5=c.rolling(5).mean()
    S["RSI(2)<10 매수→MA5 회복 매도(지수)"] = hold_positions(one(r2<10), one(c>ma5), 5)["x"].astype(float)
    ma20=c.rolling(20).mean(); sd=c.rolling(20).std()
    S["볼린저 하단 매수→중심선 매도(지수)"] = hold_positions(one(c<ma20-2*sd), one(c>ma20), 15)["x"].astype(float)
    S["돈치안 20일 돌파→10일 저점 이탈"] = hold_positions(one(c>c.rolling(20).max().shift()), one(c<c.rolling(10).min().shift()), 999)["x"].astype(float)
    S["11~4월만 보유(계절성)"] = pd.Series(np.isin(c.index.month,[11,12,1,2,3,4]).astype(float), index=c.index)
    # 월말 효과: 월 마지막 거래일 종가 매수 ~ 다음달 3번째 거래일 종가 매도
    mo = pd.Series(c.index.to_period("M"), index=c.index); rank = mo.groupby(mo).cumcount(); last = mo != mo.shift(-1)
    S["월말~월초 3일만 보유"] = (last | (rank<2)).astype(float)
    S["MA200 위 + RSI(2)<10 눌림 매수"] = hold_positions(one((r2<10)&(c>c.rolling(200).mean())), one(c>ma5), 5)["x"].astype(float)
    return S, r

def stock_feats(P):
    C,H,L,V = P["close"],P["high"],P["low"],P["volume"]
    F={}
    R = C.pct_change(fill_method=None)
    F["R"]=R
    hist = C.notna().cumsum()
    val20 = (C*V).rolling(20, min_periods=10).mean()
    F["elig"] = (hist>=252) & (C>=1000) & (val20>=1e9) & (V>0)
    F["ma5"],F["ma20"],F["ma60"],F["ma120"],F["ma200"] = [C.rolling(n).mean() for n in (5,20,60,120,200)]
    F["mom12"] = C.shift(21)/C.shift(252)-1; F["mom6"] = C.shift(21)/C.shift(126)-1; F["mom3"]=C/C.shift(63)-1
    F["hi52"] = C/C.rolling(252).max(); F["vol60"] = R.rolling(60).std(); F["ret5"]=C/C.shift(5)-1
    F["rsi2"] = rsi(C,2); F["rsi14"]=rsi(C,14)
    F["ibs"] = (C-L)/(H-L).replace(0,np.nan)
    tr = pd.concat([H-L,(H-C.shift()).abs(),(L-C.shift()).abs()]).groupby(level=0).max().reindex(C.index)
    atr = tr.ewm(alpha=1/14,adjust=False).mean()
    up, dn = H.diff(), -L.diff()
    pdm = up.where((up>dn)&(up>0),0.0); ndm = dn.where((dn>up)&(dn>0),0.0)
    pdi = 100*pdm.ewm(alpha=1/14,adjust=False).mean()/atr; ndi = 100*ndm.ewm(alpha=1/14,adjust=False).mean()/atr
    F["adx"] = (100*(pdi-ndi).abs()/(pdi+ndi)).ewm(alpha=1/14,adjust=False).mean(); F["pdi"],F["ndi"]=pdi,ndi
    F["cmf"] = (((C-L)-(H-C))/(H-L).replace(0,np.nan)*V).rolling(20).sum()/V.rolling(20).sum()
    F["hi60"] = C.rolling(60).max().shift(); F["vr"] = V/V.rolling(20).mean()
    F["sd20"] = C.rolling(20).std()
    return F

def topn(score, elig, n, rebal, ascending=False):
    s = score.where(elig)
    rk = s.rank(axis=1, ascending=ascending, method="first")
    W = (rk<=n).astype(float); W = W.div(W.sum(axis=1).replace(0,np.nan), axis=0).fillna(0)
    return W.where(rebal, np.nan).ffill().fillna(0)

def month_end(idx):
    p=pd.Series(idx.to_period("M"),index=idx); return p!=p.shift(-1)

def stock_strats(P, I, F):
    C=P["close"]; idx=C.index; ic=I.close
    me = pd.Series(month_end(idx), index=idx); wk = pd.Series(np.arange(len(idx))%5==4, index=idx)
    elig=F["elig"]; S={}
    up120 = (ic>ic.rolling(120).mean()); up60=(ic>ic.rolling(60).mean()); up200=(ic>ic.rolling(200).mean())
    gate = lambda W, g: W.mul(g.astype(float), axis=0)
    S["[기준] 유니버스 동일가중(월 리밸런싱)"] = (topn(C*0+1, elig, 10**6, me), me)
    S["모멘텀 12-1개월 상위20 (월)"] = (topn(F["mom12"], elig, 20, me), me)
    S["모멘텀 6-1개월 상위20 (월)"] = (topn(F["mom6"], elig, 20, me), me)
    S["모멘텀 3개월 상위20 (월)"] = (topn(F["mom3"], elig, 20, me), me)
    S["52주 신고가 근접 상위20 (월)"] = (topn(F["hi52"], elig, 20, me), me)
    S["저변동성 하위20 (월)"] = (topn(F["vol60"], elig, 20, me, ascending=True), me)
    S["단기 역추세: 주간 낙폭 상위20 (주)"] = (topn(F["ret5"], elig, 20, wk, ascending=True), wk)
    S["단기 역추세(상승종목만): MA200 위 주간 낙폭 상위20"] = (topn(F["ret5"], elig&(C>F["ma200"]), 20, wk, ascending=True), wk)
    # 시장 타이밍 결합 (지수 신호는 매일 확인: 깨지면 즉시 현금)
    for nm,g in (("MA60",up60),("MA120",up120),("MA200",up200)):
        S[f"모멘텀 12-1 상위20 + 지수>{nm} 필터"] = (gate(topn(F["mom12"], elig, 20, me), g), me | (g!=g.shift()))
        S[f"52주 신고가 상위20 + 지수>{nm} 필터"] = (gate(topn(F["hi52"], elig, 20, me), g), me | (g!=g.shift()))
    S["저변동성 하위20 + 지수>MA120"] = (gate(topn(F["vol60"], elig, 20, me, True), up120), me|(up120!=up120.shift()))
    # 스윙(1~3일): 이전 분석 조합
    eC = elig & (F["adx"]>25)&(F["pdi"]>F["ndi"])&(F["ibs"]<0.2)&(F["cmf"]>0)
    eA = elig & (F["ma20"]>F["ma60"])&(F["rsi2"]<5)&(F["ibs"]<0.2)
    ex5 = C>F["ma5"]
    S["스윙 C: ADX/DMI+IBS+CMF (1~3일, 5슬롯)"] = (slot_weights(hold_positions(eC, ex5, 3), 5), None)
    S["스윙 A: MA20>60+RSI2<5+IBS (1~3일, 5슬롯)"] = (slot_weights(hold_positions(eA, ex5, 3), 5), None)
    S["스윙 C + 지수>MA60"] = (slot_weights(hold_positions(eC & up60.values[:,None], ex5, 3), 5), None)
    S["스윙 A + 지수>MA60"] = (slot_weights(hold_positions(eA & up60.values[:,None], ex5, 3), 5), None)
    S["스윙 C 10슬롯"] = (slot_weights(hold_positions(eC, ex5, 3), 10), None)
    # 볼린저 하단 과매도 (상승추세 종목) → 중심선 복귀
    eBB = elig & (C < F["ma20"]-2*F["sd20"]) & (C>F["ma200"])
    S["볼린저 하단+MA200 위 → 중심선 매도 (최대10일, 10슬롯)"] = (slot_weights(hold_positions(eBB, C>F["ma20"], 10), 10), None)
    # 추세추종 돌파
    eBO = elig & (C>F["hi60"]) & (F["vr"]>2)
    S["60일 신고가+거래량2배 돌파 → MA20 이탈 매도 (10슬롯)"] = (slot_weights(hold_positions(eBO, C<F["ma20"], 60), 10), None)
    S["돌파 + 지수>MA60"] = (slot_weights(hold_positions(eBO & up60.values[:,None], C<F["ma20"], 60), 10), None)
    # 초단기 RSI14 과매도 (이전 분석 E)
    eE = elig & (F["rsi14"]<30)
    S["RSI(14)<30 매수 → MA5 회복 (1~3일, 10슬롯)"] = (slot_weights(hold_positions(eE, ex5, 3), 10), None)
    return S

def main(mkt):
    P, I, names = load_market(mkt)
    F = stock_feats(P); rows=[]; series={}
    IS, Ir = index_strats(I)
    for k,w in IS.items():
        r,W = run(w.to_frame("I"), Ir.to_frame("I"), COST["ETF"])
        m = metrics(r, "[지수] "+k); m["투자비중"]=W.sum(axis=1).mean()*100; rows.append(m); series["[지수] "+k]=r
    for k,(W,rb) in stock_strats(P, I, F).items():
        r,Wd = run(W, F["R"], COST[mkt], rebal=rb)
        m = metrics(r, "[종목] "+k); m["투자비중"]=Wd.sum(axis=1).mean()*100; rows.append(m); series["[종목] "+k]=r
    T = pd.DataFrame(rows).set_index("전략").round(2).sort_values("CAGR", ascending=False)
    T.to_csv(f"results_{mkt}.csv", encoding="utf-8-sig"); pd.DataFrame(series).to_pickle(f"series_{mkt}.pkl")
    print(f"\n===== {mkt} ({len(names)}종목) =====\n", T.to_string())

if __name__=="__main__":
    for mkt in sys.argv[1:] or ["KOSPI","KOSDAQ"]: main(mkt)
