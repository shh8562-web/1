"""보조지표 2~3개 조합 전수 탐색. 학습기간(2016-11~2021) 성과로만 순위를 매기고, 검증기간(2022~2026-11)은 확인용."""
import pandas as pd, numpy as np, itertools
from backtest import SPLIT
X = pd.read_pickle("events.pkl")
SIG = [c for c in X.columns if ":" in c]
B = X[SIG].values; HOLD = 2
R = {h: X[f"r{h}"].values for h in (1,2,3)}
grp = {(m,p): ((X.mkt==m)&((X.index<SPLIT) if p=="train" else (X.index>=SPLIT))).values for m in ("KR","US") for p in ("train","test")}
def st(mask, h):
    out={}
    for g,gm in grp.items():
        r = R[h][mask&gm]; n=len(r)
        if n<20: out[g]=(n,np.nan,np.nan,np.nan); continue
        out[g]=(n, r.mean()*100, (r>0).mean()*100, r.mean()/r.std()*np.sqrt(n))
    return out
rows=[]
idx = range(len(SIG))
for k in (1,2,3):
    for comb in itertools.combinations(idx,k):
        cats = [SIG[i].split(":")[0] for i in comb]
        if cats.count("추세")>1 or cats.count("거래량")+cats.count("수급")>1 or cats.count("변동성")>1: continue
        m = B[:,comb].all(axis=1)
        if m.sum()<200: continue
        s = st(m, HOLD)
        if s[("KR","train")][0]<60 or s[("US","train")][0]<60: continue
        row = {"combo":" + ".join(SIG[i] for i in comb), "k":k}
        for (mk,p),(n,a,w,t) in s.items(): row.update({f"{mk}_{p}_N":n, f"{mk}_{p}_avg":a, f"{mk}_{p}_win":w, f"{mk}_{p}_t":t})
        rows.append(row)
T = pd.DataFrame(rows)
T["train_score"] = T[["KR_train_t","US_train_t"]].min(axis=1)   # 두 시장 모두에서 통하는지(보수적)
T = T.sort_values("train_score", ascending=False)
T.to_csv("results_combos.csv", index=False, float_format="%.3f")
cols=["combo","KR_train_N","KR_train_avg","KR_test_N","KR_test_avg","KR_test_win","US_train_N","US_train_avg","US_test_N","US_test_avg","US_test_win","train_score"]
pd.set_option("display.width",300); pd.set_option("display.max_colwidth",80)
print(len(T), "조합 평가")
print(T[cols].head(30).round(2).to_string(index=False))
top = T.head(50)
print("\n학습 상위50 조합의 검증기간 평균: KR %.2f%% (기준 -0.19) / US %.2f%% (기준 0.02), 검증 둘다 플러스 비율 %.0f%%" % (
  top.KR_test_avg.mean(), top.US_test_avg.mean(), ((top.KR_test_avg>0)&(top.US_test_avg>0)).mean()*100))
