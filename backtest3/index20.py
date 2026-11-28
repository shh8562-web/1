"""20년(2006-11~2026-11) 지수 타이밍 검증: 한국 vs 미국. 가격 기준(배당 제외), 왕복 비용 0.05%, 현금 이자 0."""
import pandas as pd, numpy as np, pathlib
D=pathlib.Path(__file__).parent/"data"
ld=lambda s: pd.read_csv(D/f"{s}.csv",index_col=0,parse_dates=True).sort_index()
S0,MID,END="2006-11-27","2016-11-25","2026-11-27"
COST=0.0005
def bt(w, r):
    w=w.reindex(r.index).fillna(0); turn=(w-w.shift()).abs().fillna(0)
    return w.shift().fillna(0)*r - turn*COST/2
def stats(x):
    if len(x)<50: return dict(CAGR=np.nan,MDD=np.nan,샤프=np.nan)
    e=(1+x).cumprod(); yrs=(x.index[-1]-x.index[0]).days/365.25
    return dict(CAGR=(e.iloc[-1]**(1/yrs)-1)*100, MDD=((e/e.cummax())-1).min()*100, 샤프=x.mean()/x.std()*np.sqrt(252))
MK={ # 이름: (신호지수, 매매대상 수익률)
 "코스피": ("KOSPI","069500"), "코스닥": ("KOSDAQ","KOSDAQ"), "S&P500": ("SP500","SPY"), "나스닥": ("NASDAQ","QQQ")}
def series(code):
    c=ld(code).close; return c
def main():
  rows=[]; ma_rows=[]
  NS=(10,20,40,60,80,100,120,150,200)
  for name,(sig,trd) in MK.items():
      ic=series(sig); tc=series(trd).reindex(ic.index).ffill(); r=tc.pct_change()
      for n in (0,)+NS:
          w=(ic>ic.rolling(n).mean()).astype(float) if n else pd.Series(1.0,index=ic.index)
          pr=bt(w,r)
          for per,(a,b) in {"20년":(S0,END),"앞10년":(S0,MID),"최근10년":(MID,END)}.items():
              x=pr.loc[a:b].iloc[1:]; st=stats(x)
              ma_rows.append(dict(시장=name,규칙="보유" if n==0 else f"MA{n}",기간=per,**st,투자비중=w.loc[a:b].mean()*100))
  M=pd.DataFrame(ma_rows)
  M.to_csv("ma20y.csv",index=False,encoding="utf-8-sig")
  pd.set_option("display.width",250)
  for k in ("CAGR","MDD"):
      t=M.pivot_table(index="규칙",columns=["시장","기간"],values=k).reindex(["보유"]+[f"MA{n}" for n in NS])
      t=t.reindex(columns=pd.MultiIndex.from_product([list(MK),["20년","앞10년","최근10년"]]))
      print(f"\n[{k}]\n", t.round(1).to_string())
if __name__=="__main__": main()
