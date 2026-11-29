"""코스피 40일선 지수 ETF 투자 + 단타 B — 매일 판단 도우미
사용법:
  python3 daily_signal.py                 # 오늘 상태만 확인
  python3 daily_signal.py 10000000        # 투자 가능 현금(원)을 넣으면 50:50 매수 수량까지 계산
실행 시각: 장중 15:15~15:20 (코스피 현재가를 종가 대용으로 판단) 또는 장 마감 후(확정 종가).
규칙: 코스피 > 40일 이동평균 → KODEX 200 50% + KODEX 레버리지 50% 보유 / 아래 → 전량 매도, 현금.
데이터: 네이버 금융 차트. 투자 권유가 아닌 규칙 계산기입니다."""
import re, sys, json, urllib.request, pandas as pd
UA={"User-Agent":"Mozilla/5.0"}
def naver(sym,n=120):
    x=urllib.request.urlopen(urllib.request.Request(f"https://fchart.stock.naver.com/sise.nhn?symbol={sym}&timeframe=day&count={n}&requestType=0",headers=UA),timeout=30).read().decode("euc-kr")
    rows=[r.split("|") for r in re.findall(r'data="([^"]+)"',x)]
    df=pd.DataFrame(rows,columns=["date","open","high","low","close","volume"]); df["date"]=pd.to_datetime(df.date)
    return df.set_index("date").astype(float).close
k=naver("KOSPI"); e=naver("069500"); lv=naver("122630")
def sp500():
    j=json.loads(urllib.request.urlopen(urllib.request.Request("https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?range=1mo&interval=1d",headers=UA),timeout=30).read())["chart"]["result"][0]
    return pd.Series(j["indicators"]["quote"][0]["close"],index=pd.to_datetime(j["timestamp"],unit="s").normalize()).dropna()
c=k.iloc[-1]; ma40=k.iloc[-40:].mean(); prev_on=k.iloc[-2]>k.iloc[-41:-1].mean()
on=c>ma40
print(f"[{k.index[-1].date()}] 코스피 {c:,.2f} / 40일선 {ma40:,.2f} ({(c/ma40-1)*100:+.2f}%)")
print(f"KODEX 200 {e.iloc[-1]:,.0f}원 | KODEX 레버리지 {lv.iloc[-1]:,.0f}원")
print(f"전일 상태: {'ON(보유)' if prev_on else 'OFF(현금)'} → 오늘 상태: {'ON(보유)' if on else 'OFF(현금)'}")
if on and not prev_on: act="★ 매수 신호: 종가 동시호가(15:20~15:30)에 KODEX 200 50% + KODEX 레버리지 50% 매수"
elif on: act="보유 유지 (아직 보유하지 않았다면 오늘 종가에 50:50 매수)"
elif prev_on: act="★ 매도 신호: 종가 동시호가(15:20~15:30)에 보유 전량 매도 → 현금(MMF/CMA)"
else: act="현금 유지 (매매 없음)"
print("할 일:", act)
print(f"내일 ON이 되려면 코스피 종가 ≥ {k.iloc[-39:].sum()/39:,.2f} (오늘 대비 {(k.iloc[-39:].sum()/39/c-1)*100:+.1f}%)")
if len(sys.argv)>1 and on:
    cash=float(sys.argv[1]); fee=0.00025
    q2=int((cash*0.5)//(e.iloc[-1]*(1+fee))); ql=int((cash*0.5)//(lv.iloc[-1]*(1+fee)))
    print(f"매수 수량(현재가 기준, 현금 {cash:,.0f}원): KODEX 200 {q2}주(≈{q2*e.iloc[-1]:,.0f}원), KODEX 레버리지 {ql}주(≈{ql*lv.iloc[-1]:,.0f}원)")
try:
    sp=sp500(); spr=(sp.iloc[-1]/sp.iloc[-2]-1)*100
    print(f"\n[단타 B] 최근 S&P500 마감({sp.index[-1].date()}) {spr:+.2f}%")
    if on or prev_on: print("  → 추세 보유 중이므로 단타 없음")
    elif spr<=-1.5: print("  → ★ 다음 장 시작 동시호가(08:30~09:00)에 현금 전액으로 KODEX 200 시장가 매수 → 같은 날 15:20~15:30 장 마감 동시호가에 전량 매도")
    else: print("  → -1.5% 초과: 단타 없음")
except Exception as ex: print("S&P500 조회 실패:", ex)
if abs(c/ma40-1)<0.005: print("주의: 지수가 40일선과 0.5% 이내 — 종가가 바뀌면 판단이 뒤집힐 수 있음. 15:20 판단 후 확정 종가로 다시 확인")
