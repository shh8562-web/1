import pandas as pd, numpy as np
from index20 import ld, bt, stats, S0, MID, END
pd.set_option("display.width",250)
P={"20년":(S0,END),"앞10년":(S0,MID),"최근10년":(MID,END)}
def show(name, pr, w=None):
    out={"전략":name}
    for k,(a,b) in P.items():
        s=stats(pr.loc[a:b].iloc[1:]); out[f"{k} CAGR"]=round(s["CAGR"],1); out[f"{k} MDD"]=round(s["MDD"],1)
    return out
rows=[]
# 1) 체결 지연 민감도
for nm,sig,trd,ns in (("코스피","KOSPI","069500",(40,60,120)),("코스닥","KOSDAQ","KOSDAQ",(10,20,120)),("S&P500","SP500","SPY",(100,200)),("나스닥","NASDAQ","QQQ",(100,200))):
    ic=ld(sig).close; T=ld(trd).reindex(ic.index).ffill(); r=T.close.pct_change()
    rows.append(show(f"{nm} 보유", bt(pd.Series(1.0,index=ic.index),r)))
    for n in ns:
        w=(ic>ic.rolling(n).mean()).astype(float)
        rows.append(show(f"{nm} MA{n} 당일종가", bt(w,r)))
        rows.append(show(f"{nm} MA{n} 하루지연", bt(w.shift().fillna(0),r)))
R=pd.DataFrame(rows).set_index("전략"); print("[체결 지연 민감도]\n",R.to_string()); R.to_csv("delay20.csv",encoding="utf-8-sig")
# 2) 원화 기준 미국 투자 + 레버리지
fx=ld("USDKRW").close
rows=[]
for nm,trd,lev,sig in (("S&P500(SPY)","SPY","SSO","SP500"),("나스닥(QQQ)","QQQ","QLD","NASDAQ")):
    t=ld(trd).close; f=fx.reindex(t.index).ffill(); r_usd=t.pct_change(); r_krw=(1+r_usd)*(1+f.pct_change())-1
    rows.append(show(f"{nm} 보유 (달러)", bt(pd.Series(1.0,index=t.index),r_usd)))
    rows.append(show(f"{nm} 보유 (원화 환산)", bt(pd.Series(1.0,index=t.index),r_krw)))
    L=ld(lev).close.reindex(t.index).ffill(); rl=L.pct_change(); rl_krw=(1+rl)*(1+f.pct_change())-1
    rows.append(show(f"{nm} 2배 레버리지 보유 (원화)", bt(pd.Series(1.0,index=t.index),rl_krw)))
    ic=ld(sig).close.reindex(t.index).ffill(); w=(ic>ic.rolling(200).mean()).astype(float)
    # OFF 시 달러 현금 보유 → 환율 노출 유지
    fxr=f.pct_change().fillna(0); ws=w.shift().fillna(0); turn=(w-w.shift()).abs().fillna(0)
    rows.append(show(f"{nm} 2배 레버리지 + MA200 (원화, OFF시 달러현금)", ws*rl_krw+(1-ws)*fxr-turn*0.0005/2))
    r1=ld(trd).close.pct_change(); r1k=(1+r1)*(1+fxr)-1
    for n in (200,):
        rows.append(show(f"{nm} 1배 + MA{n} (원화, OFF시 달러현금)", ws*r1k+(1-ws)*fxr-turn*0.0005/2))
# 코스피 레버리지(합성: KODEX200 일수익 2배 - 연1%)
k=ld("KOSPI").close; e=ld("069500").close.reindex(k.index).ffill(); re_=e.pct_change(); act=ld("122630").close.reindex(k.index); ov=act.dropna().index
def gap(d):
    x=(2*re_-d/252).reindex(ov).iloc[1:]; a=act.pct_change().reindex(ov).iloc[1:]
    return (1+x).prod()-(1+a).prod()
lo,hi=0.0,0.2
for _ in range(60):
    md=(lo+hi)/2
    lo,hi=(md,hi) if gap(md)>0 else (lo,md)
drag=(lo+hi)/2; print("합성 레버리지 연간 비용 보정:",round(drag*100,1),"%")
rl=2*re_-drag/252
rows.append(show("코스피 KODEX200 보유", bt(pd.Series(1.0,index=k.index),re_)))
rows.append(show("코스피 2배 레버리지(합성) 보유", bt(pd.Series(1.0,index=k.index),rl)))
for n in (40,60):
    w=(k>k.rolling(n).mean()).astype(float); rows.append(show(f"코스피 2배 레버리지(합성) + MA{n}", bt(w,rl)))
R2=pd.DataFrame(rows).set_index("전략"); print("\n[원화 기준·레버리지]\n",R2.to_string()); R2.to_csv("fx_lev20.csv",encoding="utf-8-sig")
# 합성 레버리지 검증: 실제 KODEX 레버리지(122630) 겹치는 구간
a=act.pct_change().reindex(ov); s=rl.reindex(ov)
print("\n합성 vs 실제 KODEX 레버리지 연평균:", round(((1+s.dropna()).prod()**(252/len(s.dropna()))-1)*100,1), round(((1+a.dropna()).prod()**(252/len(a.dropna()))-1)*100,1))
# 환율 변화
print("원/달러:", fx.loc[S0:].iloc[0].round(0), "→", fx.iloc[-1].round(0))
