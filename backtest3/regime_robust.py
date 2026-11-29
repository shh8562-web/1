import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
import regime_mix as R
from regime_mix import run, stats, k, P, idx, X, act, L
rows=[]
for n in (80,100,120,150,200):
    upn=P(k>k.rolling(n).mean()).fillna(False).astype(bool)
    for win in (120,250,500):
        v=R.vol; vm=P((k.pct_change().rolling(20).std()*np.sqrt(252)).rolling(win).median())
        r,wl=run((upn&(v<vm)).astype(float))
        a=stats(r,"2010-03-01"); b=stats(r,"2010-03-01","2018-06-30"); c=stats(r,"2018-07-01")
        rows.append(dict(MA=n,중앙값창=win,CAGR=round(a[0],1),MDD=round(a[1],1),Calmar=round(a[2],2),전반=round(b[0],1),후반=round(c[0],1)))
print("[M6 변형 민감도, 2010-03~]"); print(pd.DataFrame(rows).to_string(index=False))
# 레버리지 시가 괴리 점검
Lr=L.reindex(idx); e=X
lgap=(Lr.open/Lr.close.shift()-1)*100; m=act&lgap.notna()
print("\n[레버리지 시가 점검] 레버리지 시가갭 - 2×KODEX200 시가갭 평균: %.3f%%p, 중앙값 %.3f%%p" % ((lgap-2*e.e_gap)[m].mean(), (lgap-2*e.e_gap)[m].median()))
print("레버리지 시가→종가 평균 %.3f%% vs 2×KODEX200 시가→종가 평균 %.3f%%" % ((Lr.close/Lr.open-1)[m].mean()*100, 2*e.e_intra[m].mean()))
