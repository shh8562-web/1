import pandas as pd, numpy as np, itertools
from backtest import stats, SPLIT
from indicators import signals
X = pd.read_pickle("events.pkl")
SIG = [c for c in X.columns if ":" in c]
CAT = {k.split(":")[0]:None for k in SIG}
def evaluate(mask, hold):
    res = {}
    for m in ("KR","US"):
        for per, sl in (("train", X.index<SPLIT), ("test", X.index>=SPLIT)):
            sub = X[mask & (X.mkt==m) & sl][f"r{hold}"]
            res[(m,per)] = stats(sub)
    return res
pd.set_option("display.width",250); pd.set_option("display.max_rows",500)
rows=[]
for hold in (1,2,3):
    base = evaluate(pd.Series(True,index=X.index), hold)
    rows.append(dict(hold=hold, signal="(기준) 매일 매수", **{f"{m}_{p}_{k}":(v or {}).get(k) for (m,p),v in base.items() for k in ("N","avg","win")}))
    for s in SIG:
        r = evaluate(X[s], hold)
        rows.append(dict(hold=hold, signal=s, **{f"{m}_{p}_{k}":(v or {}).get(k) for (m,p),v in r.items() for k in ("N","avg","win")}))
T = pd.DataFrame(rows); T.to_csv("results_single.csv", index=False, float_format="%.3f")
show = T[T.hold==2][["signal","KR_train_N","KR_train_avg","KR_test_avg","KR_test_win","US_train_N","US_train_avg","US_test_avg","US_test_win"]]
print(show.sort_values("KR_test_avg",ascending=False).round(2).to_string(index=False))
