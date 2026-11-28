"""코스피/코스닥 시총 상위 각 300종목 + 지수 + 대표 ETF 일봉(네이버 수정주가) 수집"""
import json, re, time, urllib.request, pathlib, pandas as pd
from concurrent.futures import ThreadPoolExecutor
OUT = pathlib.Path(__file__).parent/"data"; UA={"User-Agent":"Mozilla/5.0"}
def get(u):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read()
        except Exception as e: err=e; time.sleep(2*(i+1))
    raise err
def listing(mkt, n=300):
    rows=[]
    for page in range(1, 10):
        j=json.loads(get(f"https://m.stock.naver.com/api/stocks/marketValue/{mkt}?page={page}&pageSize=100"))
        for s in j["stocks"]:
            nm, cd = s["stockName"], s["itemCode"]
            if s.get("stockEndType")!="stock" or not cd.endswith("0") or "스팩" in nm or re.search(r"우[A-C]?$|\(전환\)$", nm): continue
            rows.append(dict(code=cd, name=nm, market=mkt, mcap_eok=int(s["marketValue"].replace(",",""))))
        if len(rows)>=n: break
    return rows[:n]
def chart(sym):
    x=get(f"https://fchart.stock.naver.com/sise.nhn?symbol={sym}&timeframe=day&count=2750&requestType=0").decode("euc-kr")
    rows=[r.split("|") for r in re.findall(r'data="([^"]+)"', x)]
    df=pd.DataFrame(rows,columns=["date","open","high","low","close","volume"]); df["date"]=pd.to_datetime(df.date)
    return df.set_index("date").astype(float)
if __name__=="__main__":
    L=pd.DataFrame(listing("KOSPI")+listing("KOSDAQ")); L.to_csv(OUT/"universe.csv",index=False,encoding="utf-8-sig")
    syms=list(L.code)+["KOSPI","KOSDAQ","069500","229200","114800","251340","122630","233740"]
    def job(s):
        try: chart(s).to_csv(OUT/f"{s}.csv"); return None
        except Exception as e: return (s,str(e))
    with ThreadPoolExecutor(6) as ex: errs=[e for e in ex.map(job,syms) if e]
    print(L.groupby("market").size().to_dict(), "fail:", errs)
