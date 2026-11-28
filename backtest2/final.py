"""최종 추천 전략 연도별 성과 + 혼합 포트폴리오"""
import pandas as pd, numpy as np
from engine import D, COST, metrics
from engine2 import run
pd.set_option("display.width",250)
ld=lambda s: pd.read_csv(D/f"{s}.csv",index_col=0,parse_dates=True).sort_index().close
k=ld("KOSPI"); q=ld("KOSDAQ")
def etf(code, sig_idx, n):
    e=ld(code).reindex(sig_idx.index).ffill(); r=e.pct_change()
    w=(sig_idx>sig_idx.rolling(n).mean()).astype(float) if n else e*0+1
    return run(w.to_frame("x"),r.to_frame("x"),COST["ETF"])[0]
s2k=pd.read_pickle("series2_KOSPI.pkl"); s2q=pd.read_pickle("series2_KOSDAQ.pkl")
S={
 "코스피① KODEX200 + 코스피>MA60 타이밍": etf("069500",k,60),
 "코스피② KODEX레버리지 + 코스피>MA60 (공격형)": etf("122630",k,60),
 "코스피③ 52주신고가 상위20 (거래대금200·저변동70%)": s2k["52주신고가 상위20 (거래대금200·저변동70%)"],
 "코스닥① 52주신고가 상위30(저변동70%) + 코스닥>MA120": s2q["52주신고가 상위30(저변동70%) + 지수>MA120"],
 "코스닥② 52주신고가 상위30(저변동70%) + 코스닥>MA20": s2q["52주신고가 상위30(저변동70%) + 지수>MA20"],
 "(비교) KODEX200 보유": etf("069500",k,0),
 "(비교) 코스피 지수 보유": k.pct_change(),
 "(비교) KODEX코스닥150 보유": etf("229200",q,0),
 "(비교) 코스닥 지수 보유": q.pct_change(),
}
R=pd.DataFrame(S).loc["2016-11-25":].fillna(0)
R["혼합: 코스피① 50% + 코스닥① 50%"]=0.5*R.iloc[:,0]+0.5*R.iloc[:,3]
M=pd.DataFrame([metrics(R[c],c) for c in R]).set_index("전략").drop(columns="투자비중").round(2); print(M.to_string())
Y=((1+R).groupby(R.index.year).prod()-1)*100; print("\n연도별 수익률(%)\n",Y.T.round(1).to_string())
M.to_csv("final_summary.csv",encoding="utf-8-sig"); Y.T.round(2).to_csv("final_yearly.csv",encoding="utf-8-sig")
mo=((1+R).resample("ME").prod()-1)*100; mo.round(2).to_csv("final_monthly.csv",encoding="utf-8-sig")
