"""10년 일봉 데이터 수집: 한국(네이버 수정주가) + 미국(Yahoo 수정주가)"""
import json, time, urllib.request, pandas as pd, re, pathlib
OUT = pathlib.Path(__file__).parent / "data"
KR = {"005930":"삼성전자","000660":"SK하이닉스","035420":"NAVER","035720":"카카오","005380":"현대차",
      "000270":"기아","051910":"LG화학","006400":"삼성SDI","068270":"셀트리온","207940":"삼성바이오로직스",
      "105560":"KB금융","055550":"신한지주","012330":"현대모비스","028260":"삼성물산","066570":"LG전자",
      "003550":"LG","017670":"SK텔레콤","030200":"KT","034730":"SK","015760":"한국전력",
      "032830":"삼성생명","009150":"삼성전기","018260":"삼성SDS","010130":"고려아연","011200":"HMM",
      "096770":"SK이노베이션","003670":"포스코퓨처엠","005490":"POSCO홀딩스","086790":"하나금융지주","033780":"KT&G",
      "247540":"에코프로비엠","086520":"에코프로","028300":"HLB","196170":"알테오젠","042700":"한미반도체",
      "012450":"한화에어로스페이스","010140":"삼성중공업","329180":"HD현대중공업","000810":"삼성화재","090430":"아모레퍼시픽"}
US = ["SPY","QQQ","AAPL","MSFT","AMZN","GOOGL","META","NVDA","TSLA","AMD","NFLX","JPM","BAC","XOM","CVX",
      "JNJ","PFE","UNH","WMT","HD","KO","PEP","DIS","INTC","CSCO","ORCL","CRM","ADBE","AVGO","QCOM",
      "BA","CAT","GS","MS","NKE","MCD","V","MA","COST","PYPL"]
UA = {"User-Agent":"Mozilla/5.0"}
def get(url):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception as e: time.sleep(2*(i+1)); err=e
    raise err
def kr(code):
    x = get(f"https://fchart.stock.naver.com/sise.nhn?symbol={code}&timeframe=day&count=2700&requestType=0").decode("euc-kr")
    rows = [r.split("|") for r in re.findall(r'data="([^"]+)"', x)]
    df = pd.DataFrame(rows, columns=["date","open","high","low","close","volume"])
    df["date"] = pd.to_datetime(df["date"]); df = df.set_index("date").astype(float)
    return df
def us(t):
    j = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=11y&interval=1d&events=split,div"))["chart"]["result"][0]
    q = j["indicators"]["quote"][0]; adj = j["indicators"]["adjclose"][0]["adjclose"]
    df = pd.DataFrame({"open":q["open"],"high":q["high"],"low":q["low"],"close":q["close"],"volume":q["volume"],"adj":adj},
                      index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna()
    f = df["adj"]/df["close"]   # 배당/분할 조정
    for c in ["open","high","low","close"]: df[c] *= f
    return df.drop(columns="adj")
if __name__ == "__main__":
    for c,n in KR.items():
        try: kr(c).to_csv(OUT/f"KR_{c}.csv"); print("KR",c,n)
        except Exception as e: print("FAIL",c,e)
    for t in US:
        try: us(t).to_csv(OUT/f"US_{t}.csv"); print("US",t)
        except Exception as e: print("FAIL",t,e)
