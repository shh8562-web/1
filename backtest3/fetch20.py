"""20년+ 지수·ETF 데이터: 한국(네이버), 미국(Yahoo, 가격 기준=배당 미포함으로 한국과 동일 조건), 원/달러 환율"""
import json, re, time, urllib.request, pathlib, pandas as pd
OUT=pathlib.Path(__file__).parent/"data"; UA={"User-Agent":"Mozilla/5.0"}
def get(u):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
        except Exception as e: err=e; time.sleep(2*(i+1))
    raise err
def naver(sym, n=5600):
    x=get(f"https://fchart.stock.naver.com/sise.nhn?symbol={sym}&timeframe=day&count={n}&requestType=0").decode("euc-kr")
    rows=[r.split("|") for r in re.findall(r'data="([^"]+)"',x)]
    df=pd.DataFrame(rows,columns=["date","open","high","low","close","volume"]); df["date"]=pd.to_datetime(df.date)
    return df.set_index("date").astype(float)
def yahoo(t):
    j=json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1104537600&period2=1800000000&interval=1d"))["chart"]["result"][0]
    q=j["indicators"]["quote"][0]
    return pd.DataFrame({k:q[k] for k in ("open","high","low","close","volume")},index=pd.to_datetime(j["timestamp"],unit="s").normalize()).dropna(subset=["close"])
if __name__=="__main__":
  for s in ("KOSPI","KOSDAQ","069500","122630","229200"): naver(s).to_csv(OUT/f"{s}.csv")
  for t,f in (("^GSPC","SP500"),("^IXIC","NASDAQ"),("SPY","SPY"),("QQQ","QQQ"),("SSO","SSO"),("QLD","QLD"),("KRW=X","USDKRW")): yahoo(t).to_csv(OUT/f"{f}.csv")
  for p in sorted(OUT.glob("*.csv")):
      d=pd.read_csv(p,index_col=0); print(p.stem, d.index[0], d.index[-1], len(d))
