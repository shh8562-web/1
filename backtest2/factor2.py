"""2단계: 확인된 시장 특성(고변동성 기피, 52주 신고가, 지수 추세)을 결합. 유니버스는 '그 시점' 거래대금 상위로 정해 사후선택 편향 제거."""
import numpy as np, pandas as pd, sys
from engine import load_market, metrics, hold_positions, slot_weights, COST
from engine2 import run
from strategies import stock_feats, month_end, topn
pd.set_option("display.width",250)
def rpct(x, elig): return x.where(elig).rank(axis=1, pct=True)
def main(mkt):
    P,I,_=load_market(mkt); F=stock_feats(P); C=P["close"]; V=P["volume"]; ic=I.close; idx=C.index
    me=pd.Series(month_end(idx),index=idx)
    elig=F["elig"]
    tv60=(C*V).rolling(60,min_periods=40).mean().where(elig)
    liq200=tv60.rank(axis=1,ascending=False)<=200; liq100=tv60.rank(axis=1,ascending=False)<=100
    vq=rpct(F["vol60"],elig); lowv=vq<=0.7; lowv50=vq<=0.5
    g={n:(ic>ic.rolling(n).mean()) for n in (20,60,120,200)}
    gate=lambda W,gg:(W.mul(gg.astype(float),axis=0), me|(gg!=gg.shift()))
    S={}
    S["[기준] 전 종목 동일가중"]=(topn(C*0+1,elig,10**6,me),me)
    S["[기준] 거래대금 상위200 동일가중"]=(topn(C*0+1,elig&liq200,10**6,me),me)
    S["저변동 70% 동일가중"]=(topn(C*0+1,elig&lowv,10**6,me),me)
    S["저변동 50% 동일가중"]=(topn(C*0+1,elig&lowv50,10**6,me),me)
    for N in (20,30):
        S[f"52주신고가 상위{N} (저변동70%)"]=(topn(F["hi52"],elig&lowv,N,me),me)
        S[f"52주신고가 상위{N} (거래대금200·저변동70%)"]=(topn(F["hi52"],elig&lowv&liq200,N,me),me)
    comp=(rpct(F["hi52"],elig)+ (1-vq))/2
    S["복합(신고가+저변동) 상위30"]=(topn(comp,elig,30,me),me)
    S["복합(신고가+저변동) 상위30 (거래대금200)"]=(topn(comp,elig&liq200,30,me),me)
    S["12-1모멘텀 상위30 (저변동70%)"]=(topn(F["mom12"],elig&lowv,30,me),me)
    for n in (20,60,120,200):
        S[f"52주신고가 상위30(저변동70%) + 지수>MA{n}"]=gate(topn(F["hi52"],elig&lowv,30,me),g[n])
        S[f"복합 상위30 + 지수>MA{n}"]=gate(topn(comp,elig,30,me),g[n])
        S[f"저변동50% 동일가중 + 지수>MA{n}"]=gate(topn(C*0+1,elig&lowv50,10**6,me),g[n])
    # 스윙: 거래대금 상위100 대형 유동주만
    eC=elig&liq100&(F["adx"]>25)&(F["pdi"]>F["ndi"])&(F["ibs"]<0.2)&(F["cmf"]>0)
    eA=elig&liq100&(F["ma20"]>F["ma60"])&(F["rsi2"]<5)&(F["ibs"]<0.2)
    ex5=C>F["ma5"]
    S["스윙C (거래대금상위100, 5슬롯)"]=(slot_weights(hold_positions(eC,ex5,3),5),None)
    S["스윙A (거래대금상위100, 5슬롯)"]=(slot_weights(hold_positions(eA,ex5,3),5),None)
    S["스윙C (거래대금상위100) + 저변동70%"]=(slot_weights(hold_positions(eC&lowv,ex5,3),5),None)
    S["스윙A (거래대금상위100) + 저변동70%"]=(slot_weights(hold_positions(eA&lowv,ex5,3),5),None)
    rows=[]; ser={}
    for k,(W,rb) in S.items():
        r,Wd=run(W,F["R"],COST[mkt],rebal=rb); m=metrics(r,k); m["투자비중"]=Wd.sum(axis=1).mean()*100; rows.append(m); ser[k]=r
    T=pd.DataFrame(rows).set_index("전략").round(2).sort_values("CAGR",ascending=False)
    T.to_csv(f"results2_{mkt}.csv",encoding="utf-8-sig"); pd.DataFrame(ser).to_pickle(f"series2_{mkt}.pkl")
    print(f"\n===== {mkt} =====\n",T.to_string())
if __name__=="__main__":
    for m in sys.argv[1:] or ["KOSPI","KOSDAQ"]: main(m)
