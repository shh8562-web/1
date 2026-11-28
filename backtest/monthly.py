"""실전 규칙(조합 C) 일별 평가손익 반영 포트폴리오 → 월별/연도별/누적 수익률.
규칙: 장 마감 직전 ADX(14)>25 & +DI>-DI & IBS<0.2 & CMF(20)>0 → 종가 매수,
      종가>MA5 인 날 종가 매도(아니면 3거래일째 종가), 종목당 자본 20%, 최대 5종목, 비용 KR 0.25%/US 0.05% 왕복."""
import pandas as pd, numpy as np
from indicators import features, signals
from backtest import D, COST, START
COND = ["추세: ADX>25 & +DI>-DI","역추세: IBS<0.2","수급: CMF>0"]; SLOTS=5

def run(mkt):
    px, sig, ma5 = {}, {}, {}
    for p in sorted(D.glob(f"{mkt}_*.csv")):
        df = pd.read_csv(p,index_col=0,parse_dates=True).sort_index(); df=df[df.volume>0]
        f = features(df); S = signals(f)
        px[p.stem]=df.close; ma5[p.stem]=f.ma5
        m = pd.Series(True,index=df.index)
        for c in COND: m &= S[c][1]
        sig[p.stem]=m
    P = pd.DataFrame(px).loc[START:]; M5 = pd.DataFrame(ma5).loc[START:]; SG = pd.DataFrame(sig).reindex(P.index).fillna(False)
    cash, pos, eq, ntr, wins = 1.0, {}, [], 0, 0   # pos: tk -> [shares, entry_px, days_held]
    half = COST[mkt]/2
    for d in P.index:
        row = P.loc[d]
        # 1) 청산 (종가)
        for tk in list(pos):
            sh, ep, dh = pos[tk]; dh += 1; pos[tk][2]=dh
            c = row[tk]
            if np.isnan(c): continue
            if c > M5.at[d,tk] or dh>=3:
                cash += sh*c*(1-half); ntr+=1; wins += (c*(1-half) > ep*(1+half)); del pos[tk]
        # 2) 평가금액
        val = cash + sum(sh*row[tk] for tk,(sh,ep,dh) in pos.items() if not np.isnan(row[tk]))
        # 3) 신규 진입 (종가) — 종목명 순
        for tk in SG.columns[SG.loc[d].values]:
            if len(pos)>=SLOTS: break
            if tk in pos or np.isnan(row[tk]): continue
            amt = min(val/SLOTS, cash)
            if amt<=0: break
            cash -= amt; pos[tk]=[amt*(1-half)/row[tk], row[tk], 0]
        val = cash + sum(sh*row[tk] for tk,(sh,ep,dh) in pos.items() if not np.isnan(row[tk]))
        eq.append((d,val,len(pos)))
    E = pd.DataFrame(eq,columns=["date","eq","npos"]).set_index("date")
    return E, ntr, wins

def bench(mkt):
    P = pd.concat({p.stem: pd.read_csv(p,index_col=0,parse_dates=True).close for p in D.glob(f"{mkt}_*.csv")},axis=1).sort_index().loc[START:]
    return (P.pct_change().mean(axis=1).fillna(0)+1).cumprod()

out=[]
for mkt in ("KR","US"):
    E,ntr,wins = run(mkt); e=E["eq"]
    mon = e.resample("ME").last(); mret = mon.pct_change(); mret.iloc[0]=mon.iloc[0]/1-1
    b = bench(mkt).resample("ME").last(); bret=b.pct_change(); bret.iloc[0]=b.iloc[0]-1
    tbl = pd.DataFrame({"y":mret.index.year,"m":mret.index.month,"r":mret*100}).pivot(index="y",columns="m",values="r")
    yr = e.resample("YE").last(); yret = yr.pct_change(); yret.iloc[0]=yr.iloc[0]-1
    by = bench(mkt).resample("YE").last(); byret=by.pct_change(); byret.iloc[0]=by.iloc[0]-1
    tbl["연간"]=yret.values*100; tbl["보유(벤치)"]=byret.values*100
    yrs=(e.index[-1]-e.index[0]).days/365.25; mdd=((e/e.cummax())-1).min()*100
    summ = dict(시장=mkt, 기간=f"{e.index[0].date()}~{e.index[-1].date()}", 최종배수=e.iloc[-1], 누적수익률=(e.iloc[-1]-1)*100,
        CAGR=(e.iloc[-1]**(1/yrs)-1)*100, 월평균=mret.mean()*100, 월중앙값=mret.median()*100, 월표준편차=mret.std()*100,
        플러스월비율=(mret>0).mean()*100, 최고월=mret.max()*100, 최고월시점=str(mret.idxmax().date())[:7], 최저월=mret.min()*100, 최저월시점=str(mret.idxmin().date())[:7],
        MDD=mdd, 샤프=mret.mean()/mret.std()*np.sqrt(12), 거래수=ntr, 승률=wins/ntr*100, 월평균거래=ntr/len(mret),
        평균보유종목=E.npos.mean(), 벤치누적=(bench(mkt).iloc[-1]-1)*100, 벤치월평균=bret.mean()*100)
    out.append(summ)
    tbl.round(2).to_csv(f"monthly_{mkt}.csv", encoding="utf-8-sig"); e.to_csv(f"equity_{mkt}.csv")
    pd.set_option("display.width",250)
    print(f"\n=== {mkt} 월별 수익률(%) ==="); print(tbl.round(1).to_string())
S=pd.DataFrame(out).set_index("시장").T; print("\n",S.to_string()); S.to_csv("monthly_summary.csv",encoding="utf-8-sig")
