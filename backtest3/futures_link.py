"""미국 선물(ES=S&P500, NQ=나스닥100) → 코스피 시가·장중 연계 분석 (2006-11 ~ 2026-11)
정렬: 코스피 거래일 t 아침에 알 수 있는 미국 정보 = 한국 날짜 t보다 앞선 가장 최근 미국 거래일의 선물 일간 등락(정산가 기준, 미 동부 17시).
매매 대상: KODEX 200 (동시호가로 시가 체결 가능). 왕복 비용 기본 0.05%(+슬리피지 민감도)."""
import pandas as pd, numpy as np, pathlib
D=pathlib.Path(__file__).parent/"data"; S0,MID,END="2006-11-27","2016-11-25","2026-11-27"
pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
def fut(name):
    f=pd.read_csv(D/f"{name}_daily.csv",index_col=0,parse_dates=True)
    f.index=(f.index-pd.Timedelta(hours=5)).normalize(); f=f[~f.index.duplicated(keep="last")]
    return f.close.pct_change()*100
def build():
    k=pd.read_csv(D/"KOSPI.csv",index_col=0,parse_dates=True); e=pd.read_csv(D/"069500.csv",index_col=0,parse_dates=True)
    e=e[(e.open>0)]
    X=pd.DataFrame(index=k.index)
    X["k_gap"]=(k.open/k.close.shift()-1)*100; X["k_intra"]=(k.close/k.open-1)*100; X["k_day"]=k.close.pct_change()*100
    X["e_open"],X["e_high"],X["e_low"],X["e_close"]=e.open,e.high,e.low,e.close
    X["e_gap"]=(e.open/e.close.shift()-1)*100
    for nm in ("ES","NQ"):
        r=fut(nm); us=r.index
        pos=us.searchsorted(X.index, side="left")-1   # 한국 날짜보다 앞선 마지막 미국 거래일
        X[nm]=np.where(pos>=0, r.values[np.clip(pos,0,None)], np.nan)
        X[nm+"_date"]=np.where(pos>=0, us[np.clip(pos,0,None)], pd.NaT)
    X["new_info"]=X["ES_date"]!=X["ES_date"].shift()   # 미국 휴장 등으로 새 정보가 없으면 False
    return X.loc[S0:END].dropna(subset=["k_gap","ES","e_open"])
X=build()
Xn=X[X.new_info]
print(f"표본: {len(X)}일 (새 미국 정보 있는 날 {len(Xn)}일)")
# 1) 상관
print("\n[1] 상관계수 (미국 선물 전일 등락 vs 코스피)")
for per,(a,b) in {"20년":(S0,END),"앞10년":(S0,MID),"최근10년":(MID,END)}.items():
    s=Xn.loc[a:b]
    print(f" {per}: ES↔시가갭 {s.ES.corr(s.k_gap):.2f} | ES↔장중(시가→종가) {s.ES.corr(s.k_intra):.2f} | ES↔일간(종가→종가) {s.ES.corr(s.k_day):.2f} | NQ↔시가갭 {s.NQ.corr(s.k_gap):.2f} | 갭↔장중 {s.k_gap.corr(s.k_intra):.2f}")
# 2) 방향 일치
up=Xn.ES>0
print(f"\n[2] 방향: ES 상승일 {up.mean()*100:.0f}% | ES 상승→코스피 갭상승 {(Xn.k_gap[up]>0).mean()*100:.0f}% | ES 하락→갭하락 {(Xn.k_gap[~up]<0).mean()*100:.0f}%")
print(f"    ES 상승일에 장중(시가→종가) 상승 확률 {(Xn.k_intra[up]>0).mean()*100:.0f}%, 평균 장중 {Xn.k_intra[up].mean():+.3f}% | ES 하락일 장중 상승 확률 {(Xn.k_intra[~up]>0).mean()*100:.0f}%, 평균 {Xn.k_intra[~up].mean():+.3f}%")
# 3) 구간별
bins=[-99,-2,-1,-0.5,0,0.5,1,2,99]; lab=["≤-2%","-2~-1","-1~-0.5","-0.5~0","0~0.5","0.5~1","1~2","≥2%"]
Xn=Xn.assign(구간=pd.cut(Xn.ES,bins,labels=lab))
Xn["hit1"]=(Xn.e_high/Xn.e_open-1)*100>=1; Xn["hit2"]=(Xn.e_high/Xn.e_open-1)*100>=2
Xn["e_intra"]=(Xn.e_close/Xn.e_open-1)*100
T=Xn.groupby("구간",observed=True).agg(일수=("ES","size"),평균시가갭=("k_gap","mean"),갭상승확률=("k_gap",lambda x:(x>0).mean()*100),
  평균장중=("e_intra","mean"),장중상승확률=("e_intra",lambda x:(x>0).mean()*100),장중1퍼터치=("hit1",lambda x:x.mean()*100),장중2퍼터치=("hit2",lambda x:x.mean()*100))
print("\n[3] 미국 선물(ES) 전일 등락 구간별 코스피 반응 (KODEX 200 장중 기준)\n",T.round(2).to_string())
T.round(2).to_csv("es_buckets.csv",encoding="utf-8-sig")
# 회귀: 갭 = b*ES
b=np.polyfit(Xn.ES,Xn.k_gap,1); print(f"\n    회귀: 코스피 시가갭 ≈ {b[0]:.2f} × ES 등락 {b[1]:+.2f}%  (미국 +1% → 코스피 시가 약 +{b[0]:.2f}%)")
X.to_pickle("link.pkl")
