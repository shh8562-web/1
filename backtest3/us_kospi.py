"""미국장 → 코스피 연계 분석 + '미국 상승 시 코스피 시초가 매수, +x% 익절 아니면 종가 매도' 단타 백테스트
정렬: 코스피 거래일 t 아침의 미국 정보 = t보다 앞선 마지막 미국 거래일의 현물 지수 종가 등락(S&P500, 나스닥).
매매: KODEX 200(069500) 동시호가 시가 체결. 익절은 당일 고가가 목표가 이상이면 목표가 체결로 간주.
손절 변형은 같은 날 고가·저가가 모두 닿으면 손절이 먼저 났다고 보수적으로 가정."""
import pandas as pd, numpy as np, pathlib, warnings; warnings.filterwarnings("ignore")
D=pathlib.Path(__file__).parent/"data"; S0,MID,END="2006-11-27","2016-11-25","2026-11-27"
pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
ld=lambda s: pd.read_csv(D/f"{s}.csv",index_col=0,parse_dates=True).sort_index()
def us_ret(sym):
    c=ld(sym).close; return c.pct_change()*100
def build(etf="069500"):
    k=ld("KOSPI"); k=k[k.open>0]; e=ld(etf); e=e[(e.open>0)&(e.high>0)&(e.low>0)]
    X=pd.DataFrame(index=k.index.intersection(e.index))
    X["k_gap"]=(k.open/k.close.shift()-1)*100; X["k_intra"]=(k.close/k.open-1)*100; X["k_day"]=k.close.pct_change()*100
    for c in ("open","high","low","close"): X["e_"+c]=e[c]
    X["e_prev"]=e.close.shift().reindex(X.index)
    X["e_intra"]=(X.e_close/X.e_open-1)*100; X["e_gap"]=(X.e_open/X.e_prev-1)*100
    X["e_hi"]=(X.e_high/X.e_open-1)*100; X["e_lo"]=(X.e_low/X.e_open-1)*100
    for nm,sym in (("SP","SP500"),("NQ","NASDAQ")):
        r=us_ret(sym).dropna(); us=r.index; pos=us.searchsorted(X.index,side="left")-1
        X[nm]=r.values[pos]; X[nm+"_d"]=us[pos]
    X["new"]=X.SP_d!=X.SP_d.shift()
    return X.loc[S0:END].dropna(subset=["k_gap","e_gap","SP"])
PER={"20년":(S0,END),"앞10년":(S0,MID),"최근10년":(MID,END)}

def analyze_link(X):
    Xn=X[X.new]
    print("[1] 상관계수: 미국 현물 전일 등락 vs 코스피")
    for p,(a,b) in PER.items():
        s=Xn.loc[a:b]
        print(f"  {p}: S&P↔시가갭 {s.SP.corr(s.k_gap):.2f} | 나스닥↔시가갭 {s.NQ.corr(s.k_gap):.2f} | S&P↔장중(시가→종가) {s.SP.corr(s.k_intra):+.2f} | S&P↔일간 {s.SP.corr(s.k_day):.2f} | 시가갭↔장중 {s.k_gap.corr(s.k_intra):+.2f}")
    up=Xn.SP>0
    print(f"\n[2] 방향 일치(20년): 미국 상승일 → 코스피 갭상승 {(Xn.k_gap[up]>0).mean()*100:.0f}% | 미국 하락일 → 갭하락 {(Xn.k_gap[~up]<0).mean()*100:.0f}%")
    print(f"    장중(시가→종가): 미국 상승일 상승확률 {(Xn.k_intra[up]>0).mean()*100:.0f}%, 평균 {Xn.k_intra[up].mean():+.3f}% | 미국 하락일 상승확률 {(Xn.k_intra[~up]>0).mean()*100:.0f}%, 평균 {Xn.k_intra[~up].mean():+.3f}%")
    for p,(a,b) in PER.items():
        s=Xn.loc[a:b]; bb=np.polyfit(s.SP,s.k_gap,1)[0]; print(f"    {p} 회귀: 미국 +1% → 코스피 시가 {bb:+.2f}%")
    bins=[-99,-2,-1,-0.5,0,0.5,1,2,99]; lab=["≤-2%","-2~-1%","-1~-0.5%","-0.5~0%","0~0.5%","0.5~1%","1~2%","≥2%"]
    g=Xn.assign(구간=pd.cut(Xn.SP,bins,labels=lab)).groupby("구간",observed=True)
    T=g.agg(일수=("SP","size"),평균시가갭=("k_gap","mean"),갭상승확률=("k_gap",lambda x:(x>0).mean()*100),
            장중평균=("e_intra","mean"),장중상승확률=("e_intra",lambda x:(x>0).mean()*100),
            고가1퍼도달=("e_hi",lambda x:(x>=1).mean()*100),고가2퍼도달=("e_hi",lambda x:(x>=2).mean()*100),저가1퍼하락=("e_lo",lambda x:(x<=-1).mean()*100))
    print("\n[3] S&P500 전일 등락 구간별 코스피(KODEX 200) 반응, 20년\n",T.round(2).to_string()); T.round(2).to_csv("sp_buckets.csv",encoding="utf-8-sig")
    # 수익 원천 분해
    on=(1+X.e_gap/100).prod(); intra=(1+X.e_intra/100).prod(); yrs=20
    print(f"\n[4] KODEX 200 수익 원천(20년, 비용 제외): 밤사이(전일종가→시가) 연 {(on**(1/yrs)-1)*100:+.1f}% | 장중(시가→종가) 연 {(intra**(1/yrs)-1)*100:+.1f}%")

def trade_ret(X, mask, tp=None, sl=None, cost=0.0005):
    r=X.e_intra.copy()
    if sl is not None:
        hit_sl=X.e_lo<=-sl
    if tp is not None:
        hit_tp=X.e_hi>=tp; r=np.where(hit_tp, tp, r)
    if sl is not None:
        r=np.where(hit_sl, -sl, r)   # 둘 다 닿으면 손절 우선(보수적)
    r=pd.Series(r,index=X.index)/100 - cost
    return r.where(mask, 0.0), mask
def summarize(name, r, mask):
    out={"전략":name}
    for p,(a,b) in PER.items():
        x=r.loc[a:b]; m=mask.loc[a:b]; t=x[m]; e=(1+x).cumprod(); yrs=(x.index[-1]-x.index[0]).days/365.25
        out[f"{p} CAGR"]=round((e.iloc[-1]**(1/yrs)-1)*100,1); out[f"{p} MDD"]=round(((e/e.cummax())-1).min()*100,1)
        if p=="20년":
            out["거래수"]=int(m.sum()); out["승률"]=round((t>0).mean()*100,1); out["거래당평균"]=round(t.mean()*100,3)
    return out

def strategies(X, label=""):
    rows=[]; up=X.SP>0; nq=X.NQ>0; dn=X.SP<0; allm=pd.Series(True,index=X.index)
    rows.append(summarize("(비교) KODEX 200 매수후보유", (X.e_close/X.e_prev-1).fillna(0), allm))
    rows.append(summarize("(비교) 밤사이만 보유: 종가매수→다음날 시가매도", X.e_gap/100-0.0005, allm))
    rows.append(summarize("(비교) 매일 시가매수→종가매도", *trade_ret(X, allm)))
    for tp in (None,0.5,1.0,1.5,2.0):
        nm="종가매도" if tp is None else f"+{tp}% 익절, 아니면 종가"
        rows.append(summarize(f"S&P 상승일 시가매수 → {nm}", *trade_ret(X, up, tp)))
    rows.append(summarize("나스닥 상승일 시가매수 → +1% 익절, 아니면 종가", *trade_ret(X, nq, 1.0)))
    rows.append(summarize("S&P +1% 이상일만 시가매수 → +1% 익절", *trade_ret(X, X.SP>1, 1.0)))
    rows.append(summarize("S&P 상승일 시가매수 → +1% 익절 / -1% 손절", *trade_ret(X, up, 1.0, 1.0)))
    rows.append(summarize("S&P 상승일 시가매수 → +2% 익절 / -1% 손절", *trade_ret(X, up, 2.0, 1.0)))
    # 반대 아이디어: 미국 하락으로 코스피가 갭하락 출발한 날 매수
    rows.append(summarize("[반대] S&P 하락일 시가매수 → 종가매도", *trade_ret(X, dn)))
    rows.append(summarize("[반대] 코스피 갭 -1% 이하 출발 시 시가매수 → 종가", *trade_ret(X, X.e_gap<=-1)))
    rows.append(summarize("[반대] S&P -1% 이하 & 갭하락 시가매수 → 종가", *trade_ret(X, (X.SP<=-1)&(X.e_gap<0))))
    T=pd.DataFrame(rows).set_index("전략"); print(f"\n[5] 단타 전략 백테스트 {label} (왕복 비용 0.05%)\n", T.to_string()); return T

if __name__=="__main__":
    X=build(); X.to_pickle("link.pkl"); analyze_link(X); T=strategies(X,"— KODEX 200"); T.to_csv("daytrade_kodex200.csv",encoding="utf-8-sig")
    # 비용 민감도
    up=X.SP>0
    print("\n[6] 비용 민감도 (S&P 상승일 시가매수 → +1% 익절):", {c:summarize("",*trade_ret(X,up,1.0,cost=c))["20년 CAGR"] for c in (0.0,0.0005,0.001,0.002)})
    XL=build("122630"); TL=strategies(XL,"— KODEX 레버리지(2010-02~)"); TL.to_csv("daytrade_lev.csv",encoding="utf-8-sig")
