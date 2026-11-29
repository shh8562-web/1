"""최종 투자법 3종(안정/균형/공격) 성과 + 다음 거래일 판단값 계산"""
import pandas as pd, numpy as np, warnings, io, contextlib; warnings.filterwarnings("ignore")
with contextlib.redirect_stdout(io.StringIO()):
    from regime_mix import stats, on, X, i200, r200, rlev, idx, FEE, LST, up120, vol, volmed, k
def run(wlev, dsig):
    wl=pd.Series(np.where(on,wlev,0.0),index=idx).astype(float); w2=pd.Series(np.where(on,1-wl,0.0),index=idx)
    dt=np.where((~on)&dsig, i200-2*FEE, 0.0)
    cost=(wl.diff().abs().fillna(0)+w2.diff().abs().fillna(0))*FEE
    r=pd.Series(np.where(on, w2*r200+wl*rlev, dt),index=idx)-cost
    nx=idx[idx.get_loc(LST)+1]
    if on.loc[nx]: r.loc[LST]-=2*FEE*wl.loc[nx]
    r.iloc[0]=0; return r
B=X.SP<=-1.5; M6=(up120&(vol<volmed)).astype(float)
C={"안정형":0.0,"균형형":M6,"공격형":1.0}
dep=pd.Series(0.0,index=idx); yr=pd.Series(idx.year,index=idx); fj=(idx.month==1)&(yr!=yr.shift()); dep.iloc[0]=1e7; dep[fj]=1e7
rows=[]; Y={}
hold=r200.copy(); hold.iloc[0]=0
for nm,w in list(C.items())+[("KODEX200 보유",None)]:
    r=hold if w is None else run(w,B)
    a=stats(r); b=stats(r,"2010-03-01"); c1=stats(r,"2010-03-01","2018-06-30"); c2=stats(r,"2018-07-01")
    V=0.0
    for rr,d in zip(r,dep): V=V*(1+rr)+d
    e1=(1+r).prod()*1e7
    rows.append(dict(전략=nm,**{"20년 CAGR":round(a[0],1),"20년 MDD":round(a[1],1),"2010~ CAGR":round(b[0],1),"2010~ MDD":round(b[1],1),"Calmar":round(b[2],2),"2010~18":round(c1[0],1),"2018~26":round(c2[0],1),"1천만원 일시":round(e1/1e4),"매년1천 추가(2.1억)":round(V/1e4)}))
    Y[nm]=((1+r).groupby(r.index.year).prod()-1)*100
T=pd.DataFrame(rows).set_index("전략"); pd.set_option("display.width",250); print(T.to_string()); T.to_csv("final_strategies.csv",encoding="utf-8-sig")
print(pd.DataFrame(Y).round(1).T.to_string()); pd.DataFrame(Y).round(2).to_csv("final_strategies_yearly.csv",encoding="utf-8-sig")
# 현재 상태와 다음 거래일 기준값
kk=k.dropna(); c=kk.iloc[-1]; d=kk.index[-1]
ma40=kk.iloc[-40:].mean(); ma120=kk.iloc[-120:].mean(); th40=kk.iloc[-39:].sum()/39; th120=kk.iloc[-119:].sum()/119
v20=kk.pct_change().iloc[-20:].std()*np.sqrt(252); vmed=(kk.pct_change().rolling(20).std()*np.sqrt(252)).iloc[-250:].median()
sp=pd.read_csv("data/SP500.csv",index_col=0,parse_dates=True).close; spr=sp.pct_change().iloc[-1]*100
e=pd.read_csv("data/069500.csv",index_col=0,parse_dates=True).close; lv=pd.read_csv("data/122630.csv",index_col=0,parse_dates=True).close
print(f"\n기준일 {d.date()} 코스피 {c:,.2f} | 40일선 {ma40:,.2f} ({(c/ma40-1)*100:+.1f}%) | 120일선 {ma120:,.2f} ({(c/ma120-1)*100:+.1f}%)")
print(f"다음 거래일 40일선 돌파 필요 종가: {th40:,.2f} (현재 대비 {(th40/c-1)*100:+.1f}%) | 120일선 돌파 필요: {th120:,.2f}")
print(f"20일 변동성 {v20*100:.1f}% vs 1년 중앙값 {vmed*100:.1f}% → {'낮음' if v20<vmed else '높음'}")
print(f"S&P500 최근 마감 {sp.index[-1].date()} {spr:+.2f}% | KODEX200 {e.iloc[-1]:,.0f}원 ({e.index[-1].date()}) | KODEX 레버리지 {lv.iloc[-1]:,.0f}원")
# 지난 1년 신호 발생 빈도
last=idx[idx>=idx[-1]-pd.Timedelta(days=365)]
print("최근 1년: 추세 ON 일수 비율 %.0f%%, B 신호(OFF 중) %d회"%(on.loc[last].mean()*100, int(((~on)&B).loc[last].sum())))
print("20년 평균: 연간 추세 진입 %.1f회, 연간 B 단타 %.1f회"%(((on!=on.shift())&on).sum()/20, ((~on)&B).sum()/20))
