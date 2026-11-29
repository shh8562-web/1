"""매일 투자 판단 도우미 — 실행하면 오늘(다음 거래일) 할 일을 알려줍니다.
사용법:  python3 daily_signal.py [안정형|균형형|공격형]
- 아침(08:30 전) 실행: 전날 미국 S&P500 마감으로 '단타 B' 여부 확인
- 오후(15:15~15:20) 또는 장 마감 후 실행: 코스피와 40일선·120일선·변동성으로 추세 보유 여부 확인
데이터: 네이버 금융 차트(코스피·ETF), Yahoo Finance(S&P500). 투자 권유가 아닌 규칙 계산기입니다."""
import json, re, sys, urllib.request, numpy as np, pandas as pd
UA={"User-Agent":"Mozilla/5.0"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read()
def naver(sym,n=400):
    x=get(f"https://fchart.stock.naver.com/sise.nhn?symbol={sym}&timeframe=day&count={n}&requestType=0").decode("euc-kr")
    rows=[r.split("|") for r in re.findall(r'data="([^"]+)"',x)]
    df=pd.DataFrame(rows,columns=["date","open","high","low","close","volume"]); df["date"]=pd.to_datetime(df.date)
    return df.set_index("date").astype(float)
def sp500():
    j=json.loads(get("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=1mo&interval=1d"))["chart"]["result"][0]
    s=pd.Series(j["indicators"]["quote"][0]["close"],index=pd.to_datetime(j["timestamp"],unit="s").normalize()).dropna()
    return s
mode=(sys.argv[1] if len(sys.argv)>1 else "균형형")
k=naver("KOSPI").close; e=naver("069500").close; lv=naver("122630").close; sp=sp500()
c=k.iloc[-1]; ma40=k.iloc[-40:].mean(); ma120=k.iloc[-120:].mean()
vol=k.pct_change().rolling(20).std()*np.sqrt(252); v20=vol.iloc[-1]; vmed=vol.iloc[-250:].median()
on=c>ma40; strong=(c>ma120) and (v20<vmed)
spr=(sp.iloc[-1]/sp.iloc[-2]-1)*100
print(f"=== {mode} | 코스피 기준일 {k.index[-1].date()} ===")
print(f"코스피 {c:,.2f} | 40일선 {ma40:,.2f} ({(c/ma40-1)*100:+.1f}%) | 120일선 {ma120:,.2f} ({(c/ma120-1)*100:+.1f}%)")
print(f"20일 변동성 {v20*100:.1f}% (1년 중앙값 {vmed*100:.1f}%) | S&P500 {sp.index[-1].date()} {spr:+.2f}%")
print(f"KODEX 200 {e.iloc[-1]:,.0f}원 | KODEX 레버리지 {lv.iloc[-1]:,.0f}원")
print(f"다음 거래일에 40일선 위로 올라오려면 코스피 종가 ≥ {k.iloc[-39:].sum()/39:,.2f}")
print("\n[추세 판단] (코스피 종가 기준)")
if on:
    if mode=="안정형": tgt="KODEX 200 100%"
    elif mode=="공격형": tgt="KODEX 레버리지 100%"
    else: tgt="KODEX 레버리지 100%" if strong else "KODEX 200 100%"
    print(f"  → 추세 ON: {tgt} 보유. (보유 중이면 유지, 상품이 바뀌면 종가 동시호가에 교체)")
    print("  → 추세 ON 기간에는 단타 없음.")
else:
    print("  → 추세 OFF: 주식 0%, 현금(MMF·CD금리 ETF)으로 보유. 보유 중이면 종가 동시호가에 전량 매도.")
    print("\n[단타 B 판단] (추세 OFF일 때만, 아침 08:30~09:00 동시호가)")
    if spr<=-1.5: print(f"  → S&P500 {spr:+.2f}% ≤ -1.5%: KODEX 200 시가 매수(시장가, 장 시작 동시호가) → 당일 종가 동시호가에 전량 매도")
    else: print(f"  → S&P500 {spr:+.2f}% > -1.5%: 매매 없음")
