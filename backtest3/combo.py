"""40일선 추세 + 추세 OFF 기간에만 미국 연계 단타(A·B) 결합 백테스트"""
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from us_kospi import build, trade_ret, PER
X=build(); k=pd.read_csv("data/KOSPI.csv",index_col=0,parse_dates=True).close
on=(k>k.rolling(40).mean()).reindex(X.index).shift().fillna(False).astype(bool)
hold=(X.e_close/X.e_prev-1).fillna(0)
sig=((X.e_gap-0.51*X.SP)>=1.0)|((X.SP<=-1)&(X.e_gap<0))
dt,_=trade_ret(X,sig); turn=(on!=on.shift()).astype(float)*0.0005/2
for nm,r in (("보유",hold),("MA40 단독",pd.Series(np.where(on,hold,0)-turn,index=X.index)),("MA40 + OFF 구간 단타",pd.Series(np.where(on,hold,dt)-turn,index=X.index))):
    out=[]
    for p,(a,b) in PER.items():
        x=r.loc[a:b]; e=(1+x).cumprod(); yrs=(x.index[-1]-x.index[0]).days/365.25
        out.append(f"{p} {(e.iloc[-1]**(1/yrs)-1)*100:.1f}% / {((e/e.cummax())-1).min()*100:.1f}%")
    print(nm," | ".join(out))
