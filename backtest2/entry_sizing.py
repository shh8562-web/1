"""매수 시점·매수 비중 민감도 분석 (최종 추천 전략 2종)"""
import numpy as np, pandas as pd
from engine import D, COST, metrics, load_market
from engine2 import run
from strategies import stock_feats, month_end, topn
pd.set_option("display.width",250)
ld=lambda s: pd.read_csv(D/f"{s}.csv",index_col=0,parse_dates=True).sort_index()
K=ld("KOSPI"); kc=K.close; E=ld("069500").reindex(K.index).ffill()
ec, eo = E.close, E.open
rc = ec.pct_change()
def m(r,name,W=None):
    x=metrics(r.loc["2016-11-25":],name); x["평균투자비중"]=(W.loc["2016-11-25":].mean()*100) if W is not None else np.nan; return x
rows=[]
ma60=kc.rolling(60).mean(); up=(kc>ma60)
# ── A. 코스피: 매수 시점
w=up.astype(float)
rows.append(m(run(w.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],"[시점] 신호 당일 종가 체결(기본)",w))
# 다음날 시가 체결: 비중 변경일의 수익을 시가 기준으로 분해
def next_open(w):
    wprev=w.shift().fillna(0); wprev2=w.shift(2).fillna(0)
    on = ec.shift()  # 전일 종가
    r_overnight = eo/ec.shift()-1; r_intraday = ec/eo-1
    # t일 수익 = (t-2 신호 비중)*오버나이트 + (t-1 신호 비중)*장중
    gross = (1+wprev2*r_overnight)*(1+wprev*r_intraday)-1
    turn = (wprev-wprev2).abs()
    return gross - turn*COST["ETF"]/2
rows.append(m(next_open(w),"[시점] 다음날 시가 체결",w))
w1=up.shift().fillna(False).astype(float)
rows.append(m(run(w1.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],"[시점] 하루 늦게(다음날 종가) 체결",w1))
c2=(up & up.shift()).astype(float); c2_exit=(~up & ~up.shift().fillna(True))
st=np.zeros(len(up)); s=0
for i,(a,b) in enumerate(zip((up&up.shift().fillna(False)).values, (~up&~up.shift().fillna(True)).values)):
    if a: s=1
    elif b: s=0
    st[i]=s
wc=pd.Series(st,index=up.index)
rows.append(m(run(wc.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],"[시점] 2일 연속 확인 후 매수/매도",wc))
band=np.zeros(len(kc)); s=0
for i,(c,mm) in enumerate(zip(kc.values,ma60.values)):
    if np.isnan(mm): band[i]=0; continue
    if c>mm*1.01: s=1
    elif c<mm*0.99: s=0
    band[i]=s
wb=pd.Series(band,index=kc.index)
rows.append(m(run(wb.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],"[시점] ±1% 밴드(휩소 방지)",wb))
# 분할매수: 신호 후 3일에 걸쳐 1/3씩
ws=w.rolling(3,min_periods=1).mean()
rows.append(m(run(ws.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],"[시점] 3일 분할매수·분할매도",ws))
# 눌림 매수: 신호 ON 상태에서 RSI(2)<30 첫 날 진입 (최대 10일 대기)
d=kc.diff(); rs=d.clip(lower=0).ewm(alpha=.5,adjust=False).mean()/(-d.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); r2=100-100/(1+rs)
st=np.zeros(len(kc)); s=0; wait=0
for i in range(len(kc)):
    if not up.iloc[i]: s=0; wait=0
    elif s==0:
        wait+=1
        if r2.iloc[i]<30 or wait>=10: s=1
    st[i]=s
wp=pd.Series(st,index=kc.index)
rows.append(m(run(wp.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],"[시점] 상승신호 후 눌림(RSI2<30) 대기 매수",wp))
# ── B. 코스피: 매수 비중
for keep in (0.3,0.5):
    wk=up.astype(float)*(1-keep)+keep
    rows.append(m(run(wk.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],f"[비중] MA60 아래에서도 {int(keep*100)}% 유지",wk))
wg=((kc>kc.rolling(20).mean()).astype(float)+(kc>kc.rolling(60).mean())+(kc>kc.rolling(120).mean()))/3
rows.append(m(run(wg.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],"[비중] 단계식: MA20/60/120 위 개수×33%",wg))
vol=rc.rolling(20).std()*np.sqrt(252)
for tv in (0.12,0.18):
    wv=(up.astype(float)*(tv/vol).clip(upper=1)).fillna(0)
    rows.append(m(run(wv.to_frame("x"),rc.to_frame("x"),COST["ETF"])[0],f"[비중] MA60 + 변동성 목표 {int(tv*100)}%",wv))
L=ld("122630").close.reindex(K.index).ffill().pct_change()
for lw in (0.3,0.5):
    R2=pd.DataFrame({"e":rc,"l":L}); W2=pd.DataFrame({"e":up*(1-lw),"l":up*lw}).astype(float)
    r,_=run(W2,R2,COST["ETF"]); rows.append(m(r,f"[비중] MA60 ON 시 KODEX200 {int((1-lw)*100)}% + 레버리지 {int(lw*100)}%",up.astype(float)*(1+lw)))
A=pd.DataFrame(rows).set_index("전략")[["CAGR","MDD","샤프","학습CAGR","검증CAGR","평균투자비중"]].round(2)
print("===== 코스피 (KODEX200 + 코스피>MA60) =====\n",A.to_string()); A.to_csv("entry_sizing_KOSPI.csv",encoding="utf-8-sig")

# ── C/D. 코스닥 전략
P,I,_=load_market("KOSDAQ"); F=stock_feats(P); C=P["close"]; O=P["open"]; idx=C.index; ic=I.close
elig=F["elig"]; vq=F["vol60"].where(elig).rank(axis=1,pct=True); lowv=vq<=0.7
g20=ic>ic.rolling(20).mean()
def strat(rebal, N=30, gate=g20, weight="eq", partial=0.0, score=None):
    sc=F["hi52"] if score is None else score
    T=topn(sc,elig&lowv,N,rebal)
    if weight=="ivol":
        iv=(1/F["vol60"]).where(T>0); T=iv.div(iv.sum(axis=1),axis=0).fillna(0); T=T.where(rebal,np.nan).ffill().fillna(0)
    gf=gate.astype(float)*(1-partial)+partial
    rb=rebal|(gate!=gate.shift())
    r,W=run(T.mul(gf,axis=0),F["R"],COST["KOSDAQ"],rebal=rb); return r,W.sum(axis=1)
rows=[]
me=pd.Series(month_end(idx),index=idx)
p=pd.Series(idx.to_period("M"),index=idx); dn=p.groupby(p).cumcount()
mid=pd.Series((dn==9).values,index=idx)
biw=me|mid
wk=pd.Series(np.arange(len(idx))%5==4,index=idx)
for nm,rb in (("[시점] 월말 리밸런싱(기본)",me),("[시점] 월중(10번째 거래일) 리밸런싱",mid),("[시점] 2주마다 리밸런싱",biw),("[시점] 매주 리밸런싱",wk)):
    r,W=strat(rb); rows.append(m(r,nm,W))
# 다음날 시가 체결 근사: 신호 1일 지연
r,W=strat(me.shift().fillna(False), gate=g20.shift().fillna(False)); rows.append(m(r,"[시점] 하루 늦게 체결(신호 다음날)",W))
for N in (10,20,30,50):
    r,W=strat(me,N=N); rows.append(m(r,f"[비중] 종목 수 {N}개 동일비중",W))
r,W=strat(me,weight="ivol"); rows.append(m(r,"[비중] 30종목 변동성 역가중",W))
for pa in (0.3,0.5):
    r,W=strat(me,partial=pa); rows.append(m(r,f"[비중] 지수 MA20 아래에서도 {int(pa*100)}% 유지",W))
r,W=strat(me,gate=g20&(ic>ic.rolling(120).mean())); rows.append(m(r,"[비중] MA20·MA120 둘 다 위일 때만",W))
g2=(g20.astype(float)+(ic>ic.rolling(120).mean()))/2
T=topn(F["hi52"],elig&lowv,30,me); rr,WW=run(T.mul(g2,axis=0),F["R"],COST["KOSDAQ"],rebal=me|(g2!=g2.shift())); rows.append(m(rr,"[비중] 단계식: MA20/MA120 위 개수×50%",WW.sum(axis=1)))
B=pd.DataFrame(rows).set_index("전략")[["CAGR","MDD","샤프","학습CAGR","검증CAGR","평균투자비중"]].round(2)
print("\n===== 코스닥 (52주신고가30·저변동 + 코스닥>MA20) =====\n",B.to_string()); B.to_csv("entry_sizing_KOSDAQ.csv",encoding="utf-8-sig")
