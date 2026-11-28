"""지수 타이밍 신호를 실제 ETF에 적용 + 이동평균 기간 민감도(과최적화 점검)"""
import numpy as np, pandas as pd
from engine import D, COST, metrics, START
from engine2 import run
pd.set_option("display.width",250)
ld=lambda s: pd.read_csv(D/f"{s}.csv",index_col=0,parse_dates=True).sort_index()
rows=[]
# 1) 민감도: 지수 > MA(n) 보유
for mkt in ("KOSPI","KOSDAQ"):
    c=ld(mkt).close; r=c.pct_change()
    for n in (5,10,15,20,30,40,60,80,100,120,150,200):
        w=(c>c.rolling(n).mean()).astype(float)
        m=metrics(run(w.to_frame("x"),r.to_frame("x"),COST["ETF"])[0], f"{mkt} 지수>MA{n}"); m["시장"]=mkt; m["n"]=n; rows.append(m)
S=pd.DataFrame(rows); print(S.pivot(index="n",columns="시장",values=["CAGR","MDD","학습CAGR","검증CAGR"]).round(1).to_string())
S.to_csv("ma_sensitivity.csv",index=False,encoding="utf-8-sig")
# 2) 실제 ETF 적용 (신호=지수, 매매=ETF 종가)
rows=[]
for mkt, etfs, nset in (("KOSPI",{"069500":"KODEX 200","122630":"KODEX 레버리지"},(60,120)),("KOSDAQ",{"229200":"KODEX 코스닥150","233740":"KODEX 코스닥150레버리지"},(10,20))):
    ic=ld(mkt).close
    for code,nm in etfs.items():
        e=ld(code).close.reindex(ic.index).ffill(); r=e.pct_change()
        rows.append(metrics(run((e*0+1).to_frame("x"),r.to_frame("x"),COST["ETF"])[0], f"{nm} 보유"))
        for n in nset:
            w=(ic>ic.rolling(n).mean()).astype(float)
            rows.append(metrics(run(w.to_frame("x"),r.to_frame("x"),COST["ETF"])[0], f"{nm} + {mkt}지수>MA{n} 타이밍"))
print(pd.DataFrame(rows).set_index("전략").drop(columns="투자비중").round(2).to_string())
pd.DataFrame(rows).to_csv("etf_timing.csv",index=False,encoding="utf-8-sig")
