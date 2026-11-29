"""최근 2년: 실제 코스피 개장(09:00 KST = 00:00 UTC) 직전까지의 ES 선물 움직임 분석
- US장 등락: 미 동부 16:00 직전 봉 종가 기준 전일 대비
- 장후 선물 등락(Globex 저녁): 미 동부 16시 종가 → 코스피 개장 직전
- 9시 기준 선물 24시간 등락: 전날 코스피 개장 시점 → 오늘 개장 시점"""
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from us_kospi import build, trade_ret
h=pd.read_csv("data/ES_1h.csv",index_col=0,parse_dates=True); h.index=h.index.tz_localize("UTC")
end=h.index+pd.Timedelta(hours=1)   # 봉 종료 시각
X=build(); X=X.loc["2024-07-10":]
rows=[]
for d in X.index:
    kopen=pd.Timestamp(d).tz_localize("Asia/Seoul").replace(hour=9).tz_convert("UTC")
    pre=h.close[end<=kopen]
    if len(pre)==0: continue
    p_open=pre.iloc[-1]; t_open=pre.index[-1]
    if (kopen-t_open)>pd.Timedelta(hours=3): continue   # 선물 휴장 등
    # 직전 미국 현물 마감(16:00 ET) 시점 선물가
    et_end=(end.tz_convert("America/New_York"))
    m=(et_end<=kopen.tz_convert("America/New_York")) & (et_end.hour==16) & (et_end.minute==0)
    m2=(et_end<=kopen.tz_convert("America/New_York")) & (et_end.hour<=16)
    p_close=h.close[m2].iloc[-1] if m2.any() else np.nan
    prev_k=X.index[X.index.get_loc(d)-1] if X.index.get_loc(d)>0 else None
    rows.append(dict(date=d,p_open=p_open,p_close=p_close))
F=pd.DataFrame(rows).set_index("date")
F["evening"]=(F.p_open/F.p_close-1)*100           # 미국장 마감 후 ~ 코스피 개장
F["fut24"]=F.p_open.pct_change()*100              # 9시 기준 24시간 선물 등락
Y=X.join(F,how="inner").dropna(subset=["evening","fut24"])
print(f"표본 {len(Y)}일 ({Y.index[0].date()}~{Y.index[-1].date()})")
print(f"상관: S&P 현물↔시가갭 {Y.SP.corr(Y.k_gap):.2f} | 9시 선물24h↔시가갭 {Y.fut24.corr(Y.k_gap):.2f} | 장후 선물↔시가갭 {Y.evening.corr(Y.k_gap):.2f}")
print(f"      9시 선물24h↔장중(시가→종가) {Y.fut24.corr(Y.k_intra):+.2f} | 장후 선물↔장중 {Y.evening.corr(Y.k_intra):+.2f}")
b=np.linalg.lstsq(np.c_[Y.SP,Y.evening,np.ones(len(Y))],Y.k_gap,rcond=None)[0]
print(f"회귀: 시가갭 = {b[0]:.2f}×미국장 + {b[1]:.2f}×장후선물 {b[2]:+.2f}  (장후 선물 1%가 미국장 1%보다 시가에 {b[1]/b[0]:.1f}배 크게 반영)")
up=Y.fut24>0
print(f"9시 선물 상승일 {up.mean()*100:.0f}% → 갭상승 {(Y.k_gap[up]>0).mean()*100:.0f}%, 장중 평균 {Y.e_intra[up].mean():+.3f}%, 장중 상승확률 {(Y.e_intra[up]>0).mean()*100:.0f}%")
print(f"9시 선물 하락일 → 갭하락 {(Y.k_gap[~up]<0).mean()*100:.0f}%, 장중 평균 {Y.e_intra[~up].mean():+.3f}%")
def s(mask,tp,nm):
    r,m=trade_ret(Y,mask,tp); e=(1+r).cumprod(); t=r[m]
    print(f"  {nm}: 거래 {int(m.sum())}회, 승률 {(t>0).mean()*100:.0f}%, 거래당 {t.mean()*100:+.3f}%, 누적 {(e.iloc[-1]-1)*100:+.1f}%")
print(f"\n최근 {len(Y)}거래일 단타 결과 (KODEX 200, 비용 0.05%) — 비교: 보유 누적 {((Y.e_close/Y.e_prev).prod()-1)*100:+.1f}%")
for tp in (None,1.0,2.0): s(up,tp,f"9시 선물 상승 → 시가매수 {'종가' if tp is None else f'+{tp}% 익절'}")
s(Y.fut24>0.5,1.0,"9시 선물 +0.5% 이상 → +1% 익절")
s((Y.SP>0)&(Y.evening>0),1.0,"미국장 상승 + 장후 선물도 상승 → +1% 익절")
Y[["SP","evening","fut24","k_gap","k_intra","e_intra"]].to_csv("futures_1h_daily.csv",encoding="utf-8-sig")
