"""현재 상장된 코스피/코스닥 전 종목(우선주·스팩·ETF 제외) 수집 → 생존편향 중 '시총 사후선택' 편향 제거"""
import json, re, pathlib, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from fetch import get, chart, OUT
def listing_all(mkt):
    rows=[]; page=1
    while True:
        j=json.loads(get(f"https://m.stock.naver.com/api/stocks/marketValue/{mkt}?page={page}&pageSize=100"))
        st=j.get("stocks",[])
        if not st: break
        for s in st:
            nm,cd=s["stockName"],s["itemCode"]
            if s.get("stockEndType")!="stock" or not cd.endswith("0") or "스팩" in nm or re.search(r"우[A-C]?$|\(전환\)$",nm): continue
            rows.append(dict(code=cd,name=nm,market=mkt,mcap_eok=int(s["marketValue"].replace(",",""))))
        page+=1
    return rows
L=pd.DataFrame(listing_all("KOSPI")+listing_all("KOSDAQ")).drop_duplicates("code")
L.to_csv(OUT/"universe_all.csv",index=False,encoding="utf-8-sig")
have={p.stem for p in OUT.glob("*.csv")}
todo=[c for c in L.code if c not in have]
def job(s):
    try: chart(s).to_csv(OUT/f"{s}.csv"); return None
    except Exception as e: return s
with ThreadPoolExecutor(8) as ex: errs=[e for e in ex.map(job,todo) if e]
print(L.groupby("market").size().to_dict(), "new", len(todo), "fail", len(errs), errs[:10])
