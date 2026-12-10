#!/usr/bin/env python3
"""Model va real stansiya farqini hisoblaydi va oddiy tuzatish (kalibrovka) qiladi.
Ishlatish: python scripts/analyze.py   (kamida bir necha yuz qator bo'lsa ma'noli)"""
import glob, math
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.model_selection import TimeSeriesSplit

df = pd.concat([pd.read_csv(p) for p in sorted(glob.glob("data/obs-*.csv"))], ignore_index=True)
df = df.dropna(subset=["station_aqi", "model_aqi", "temp", "rh", "wind", "pressure"])
df["ts_utc"] = pd.to_datetime(df["ts_utc"])
df = df.sort_values("ts_utc")
df["hour"] = df["ts_utc"].dt.hour
print(f"Qatorlar: {len(df)}, stansiyalar: {df.uid.nunique()}, davr: {df.ts_utc.min()} .. {df.ts_utc.max()}")
if len(df) < 200:
    raise SystemExit("Ma'lumot hali kam (kamida ~200 qator kerak).")

def mae(a, b): return float((a - b).abs().mean())
def rmse(a, b): return float(math.sqrt(((a - b) ** 2).mean()))
print(f"Model xatosi (xom): MAE={mae(df.model_aqi, df.station_aqi):.1f}  RMSE={rmse(df.model_aqi, df.station_aqi):.1f}  "
      f"o'rtacha siljish={float((df.model_aqi - df.station_aqi).mean()):.1f} (manfiy = model past ko'rsatadi)")

X = df[["model_aqi", "model_pm25", "temp", "rh", "wind", "pressure", "cloud", "hour"]].fillna(0)
y = df["station_aqi"]
res = []
for tr, te in TimeSeriesSplit(n_splits=4).split(X):
    m = Ridge(alpha=1.0).fit(X.iloc[tr], y.iloc[tr])
    p = pd.Series(m.predict(X.iloc[te]), index=X.index[te])
    res.append((mae(df.model_aqi.iloc[te], y.iloc[te]), mae(p, y.iloc[te])))
raw = sum(r[0] for r in res) / len(res); cal = sum(r[1] for r in res) / len(res)
print(f"Vaqt bo'yicha tekshiruv (kelajakni bashorat): xom MAE={raw:.1f} -> tuzatilgan MAE={cal:.1f}  ({(1 - cal / raw) * 100:.0f}% yaxshilandi)")
