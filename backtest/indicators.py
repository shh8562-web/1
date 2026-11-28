"""보조지표 계산 + 신호(조건) 정의. 모든 값은 t일 종가까지의 정보만 사용."""
import numpy as np, pandas as pd

def ema(s, n): return s.ewm(span=n, adjust=False).mean()
def rma(s, n): return s.ewm(alpha=1/n, adjust=False).mean()

def rsi(c, n):
    d = c.diff(); up = rma(d.clip(lower=0), n); dn = rma(-d.clip(upper=0), n)
    return 100 - 100/(1+up/dn.replace(0, np.nan))

def features(df):
    o,h,l,c,v = df.open, df.high, df.low, df.close, df.volume
    f = pd.DataFrame(index=df.index)
    for n in (5,10,20,60,120,200): f[f"ma{n}"] = c.rolling(n).mean()
    f["rsi2"], f["rsi14"] = rsi(c,2), rsi(c,14)
    f["crsi"] = None
    # Connors RSI 요소: streak RSI + ROC 백분위
    streak = np.zeros(len(c)); cv = c.values
    for i in range(1,len(c)):
        streak[i] = (streak[i-1]+1 if streak[i-1]>0 else 1) if cv[i]>cv[i-1] else ((streak[i-1]-1 if streak[i-1]<0 else -1) if cv[i]<cv[i-1] else 0)
    f["crsi"] = (rsi(c,3) + rsi(pd.Series(streak,index=c.index),2) + c.pct_change().rolling(100).rank(pct=True)*100)/3
    ll, hh = l.rolling(14).min(), h.rolling(14).max()
    f["stoch_k"] = 100*(c-ll)/(hh-ll); f["stoch_slow"] = f.stoch_k.rolling(3).mean(); f["stoch_d"] = f.stoch_slow.rolling(3).mean()
    f["willr"] = -100*(hh-c)/(hh-ll)
    tp = (h+l+c)/3; md = tp.rolling(20).apply(lambda x: np.abs(x-x.mean()).mean(), raw=True)
    f["cci"] = (tp - tp.rolling(20).mean())/(0.015*md)
    f["macd"] = ema(c,12)-ema(c,26); f["macd_sig"] = ema(f.macd,9); f["macd_hist"] = f.macd - f.macd_sig
    sd = c.rolling(20).std(); f["bb_up"], f["bb_dn"] = f.ma20+2*sd, f.ma20-2*sd
    f["pctb"] = (c-f.bb_dn)/(f.bb_up-f.bb_dn); f["bbw"] = (f.bb_up-f.bb_dn)/f.ma20
    tr = pd.concat([h-l, (h-c.shift()).abs(), (l-c.shift()).abs()], axis=1).max(axis=1)
    f["atr"] = rma(tr,14); f["atr_pct"] = f.atr/c
    upm, dnm = h.diff(), -l.diff()
    pdm = pd.Series(np.where((upm>dnm)&(upm>0), upm, 0.), index=c.index); ndm = pd.Series(np.where((dnm>upm)&(dnm>0), dnm, 0.), index=c.index)
    f["pdi"], f["ndi"] = 100*rma(pdm,14)/f.atr, 100*rma(ndm,14)/f.atr
    f["adx"] = rma(100*(f.pdi-f.ndi).abs()/(f.pdi+f.ndi), 14)
    f["kc_dn"] = ema(c,20) - 2*f.atr; f["kc_up"] = ema(c,20) + 2*f.atr
    f["don_hi20"], f["don_lo20"] = h.rolling(20).max().shift(), l.rolling(20).min().shift()
    f["obv"] = (np.sign(c.diff()).fillna(0)*v).cumsum(); f["obv_ma20"] = f.obv.rolling(20).mean()
    mf = tp*v; pos = mf.where(tp>tp.shift(),0).rolling(14).sum(); neg = mf.where(tp<tp.shift(),0).rolling(14).sum()
    f["mfi"] = 100 - 100/(1+pos/neg.replace(0,np.nan))
    f["cmf"] = (((c-l)-(h-c))/(h-l).replace(0,np.nan)*v).rolling(20).sum()/v.rolling(20).sum()
    f["vol_ratio"] = v/v.rolling(20).mean()
    f["ibs"] = (c-l)/(h-l).replace(0,np.nan)                    # Internal Bar Strength
    f["disp20"] = c/f.ma20*100                                  # 이격도
    f["roc10"] = c.pct_change(10)*100
    f["ret1"] = c.pct_change()*100
    f["gap"] = (o/c.shift()-1)*100
    tenkan = (h.rolling(9).max()+l.rolling(9).min())/2; kijun = (h.rolling(26).max()+l.rolling(26).min())/2
    f["tenkan"], f["kijun"] = tenkan, kijun
    f["span_a"] = ((tenkan+kijun)/2).shift(26); f["span_b"] = ((h.rolling(52).max()+l.rolling(52).min())/2).shift(26)
    f["low3"] = (c<c.shift()) & (c.shift()<c.shift(2)) & (c.shift(2)<c.shift(3))
    f["c"], f["h"], f["l"], f["o"] = c, h, l, c*0+o
    # Parabolic SAR
    sar = np.zeros(len(c)); trend = np.ones(len(c)); af=0.02; hv, lv = h.values, l.values
    ep = hv[0]; sar[0]=lv[0]
    for i in range(1,len(c)):
        sar[i] = sar[i-1] + af*(ep-sar[i-1])
        if trend[i-1]==1:
            sar[i] = min(sar[i], lv[i-1], lv[i-2] if i>1 else lv[i-1])
            if lv[i] < sar[i]: trend[i]=-1; sar[i]=ep; ep=lv[i]; af=0.02
            else:
                trend[i]=1
                if hv[i]>ep: ep=hv[i]; af=min(af+0.02,0.2)
        else:
            sar[i] = max(sar[i], hv[i-1], hv[i-2] if i>1 else hv[i-1])
            if hv[i] > sar[i]: trend[i]=1; sar[i]=ep; ep=hv[i]; af=0.02
            else:
                trend[i]=-1
                if lv[i]<ep: ep=lv[i]; af=min(af+0.02,0.2)
    f["sar_trend"] = trend
    return f

def cross_up(a, b): return (a > b) & (a.shift() <= b.shift())

def signals(f):
    """조건 사전: 이름 -> (카테고리, bool Series)"""
    S = {}
    c = f.c
    # ── 추세 필터 (국면)
    S["추세: 종가>MA200"]          = ("trend", c > f.ma200)
    S["추세: 종가>MA60"]           = ("trend", c > f.ma60)
    S["추세: MA20>MA60"]           = ("trend", f.ma20 > f.ma60)
    S["추세: MA5>MA20>MA60 정배열"] = ("trend", (f.ma5>f.ma20)&(f.ma20>f.ma60))
    S["추세: 일목 구름 위"]         = ("trend", c > f[["span_a","span_b"]].max(axis=1))
    S["추세: ADX>25 & +DI>-DI"]    = ("trend", (f.adx>25)&(f.pdi>f.ndi))
    S["추세: ADX<20 (횡보)"]        = ("trend", f.adx<20)
    S["추세: PSAR 상승"]            = ("trend", f.sar_trend==1)
    # ── 과매도/눌림 (역추세 트리거)
    S["역추세: RSI(2)<10"]          = ("trigger", f.rsi2<10)
    S["역추세: RSI(2)<5"]           = ("trigger", f.rsi2<5)
    S["역추세: RSI(14)<30"]         = ("trigger", f.rsi14<30)
    S["역추세: ConnorsRSI<15"]      = ("trigger", f.crsi<15)
    S["역추세: 스토캐스틱%K<20"]    = ("trigger", f.stoch_k<20)
    S["역추세: Williams%R<-90"]     = ("trigger", f.willr<-90)
    S["역추세: CCI<-100"]           = ("trigger", f.cci<-100)
    S["역추세: 볼린저 하단 이탈"]   = ("trigger", c < f.bb_dn)
    S["역추세: %B<0.2"]             = ("trigger", f.pctb<0.2)
    S["역추세: 켈트너 하단 이탈"]   = ("trigger", c < f.kc_dn)
    S["역추세: IBS<0.2"]            = ("trigger", f.ibs<0.2)
    S["역추세: 이격도(20)<95"]      = ("trigger", f.disp20<95)
    S["역추세: 3일 연속 하락"]      = ("trigger", f.low3.astype(bool))
    S["역추세: MFI<20"]             = ("trigger", f.mfi<20)
    S["역추세: 당일 -3% 이상 급락"] = ("trigger", f.ret1<-3)
    S["역추세: 10일 신저가"]        = ("trigger", c <= c.rolling(10).min())
    # ── 모멘텀/돌파 (추세추종 트리거)
    S["돌파: 20일 신고가(돈치안)"]  = ("trigger", c > f.don_hi20)
    S["돌파: 볼린저 상단 돌파"]     = ("trigger", c > f.bb_up)
    S["돌파: MACD 골든크로스"]      = ("trigger", cross_up(f.macd, f.macd_sig))
    S["돌파: MACD 0선 상향"]        = ("trigger", cross_up(f.macd, f.macd*0))
    S["돌파: 스토캐스틱 골든크로스(<30)"] = ("trigger", cross_up(f.stoch_slow, f.stoch_d)&(f.stoch_d<30))
    S["돌파: MA5/20 골든크로스"]    = ("trigger", cross_up(f.ma5, f.ma20))
    S["돌파: RSI(14)>70"]           = ("trigger", f.rsi14>70)
    S["돌파: 전환선>기준선 교차"]   = ("trigger", cross_up(f.tenkan, f.kijun))
    S["돌파: 볼린저 스퀴즈 후 상단돌파"] = ("trigger", (c>f.bb_up)&(f.bbw.shift() < f.bbw.rolling(120).quantile(0.2).shift()))
    S["돌파: 당일 +3% 이상 급등"]   = ("trigger", f.ret1>3)
    S["돌파: PSAR 상승 전환"]       = ("trigger", (f.sar_trend==1)&(f.sar_trend.shift()==-1))
    S["돌파: CCI +100 상향"]        = ("trigger", cross_up(f.cci, f.cci*0+100))
    # ── 거래량/수급 확인
    S["거래량: 20일평균 2배↑"]      = ("volume", f.vol_ratio>2)
    S["거래량: 20일평균 0.8배↓(마름)"] = ("volume", f.vol_ratio<0.8)
    S["수급: OBV>OBV MA20"]         = ("volume", f.obv>f.obv_ma20)
    S["수급: CMF>0"]                = ("volume", f.cmf>0)
    # ── 변동성
    S["변동성: ATR% 상위(>3%)"]     = ("vol", f.atr_pct>0.03)
    S["변동성: ATR% 하위(<2%)"]     = ("vol", f.atr_pct<0.02)
    return {k:(cat, s.fillna(False).astype(bool)) for k,(cat,s) in S.items()}
