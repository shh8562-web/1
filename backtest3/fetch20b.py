import re, pandas as pd, pathlib
from fetch20 import get, OUT
def naver_range(sym, start="20050101", end="20261231"):
    x=get(f"https://fchart.stock.naver.com/siseJson.nhn?symbol={sym}&requestType=1&startTime={start}&endTime={end}&timeframe=day").decode("utf-8","ignore")
    rows=re.findall(r'\["(\d{8})",\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)',x)
    df=pd.DataFrame(rows,columns=["date","open","high","low","close","volume"]); df["date"]=pd.to_datetime(df.date)
    return df.set_index("date").astype(float)
for s in ("KOSPI","KOSDAQ","069500","122630","229200"):
    d=naver_range(s); d.to_csv(OUT/f"{s}.csv"); print(s,d.index[0].date(),d.index[-1].date(),len(d))
