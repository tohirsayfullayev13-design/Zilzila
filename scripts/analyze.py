"""Model (CAMS) vs real stations. Usage: python scripts/analyze.py data/obs-2026-12.csv"""
import sys, re, glob
import numpy as np, pandas as pd
from sklearn.linear_model import LinearRegression

files = sys.argv[1:] or sorted(glob.glob('data/obs-*.csv'))
df = pd.concat([pd.read_csv(f, on_bad_lines='skip') for f in files]).dropna(subset=['cloud'])
df['ts'] = pd.to_datetime(df.ts_utc, utc=True)
df['st'] = pd.to_datetime(df.station_time, utc=True, errors='coerce')
df['age'] = (df.ts - df.st).dt.total_seconds() / 60

def pm25aqi(v):
    B = [[0,9,0,50],[9.1,35.4,51,100],[35.5,55.4,101,150],[55.5,125.4,151,200],[125.5,225.4,201,300],[225.5,325.4,301,500]]
    v = np.floor(v * 10) / 10
    if v > 325.4: return 500
    b = next(x for x in B if v <= x[1])
    return round((b[3]-b[2])/(b[1]-b[0])*(v-b[0])+b[2])
df['m_pm'] = df.model_pm25.apply(pm25aqi)

# boshqa davlat stansiyalari (Qozog'iston harflari, Xo'jand, Dushanbe, Ashgabat, Tojik Guliston)
foreign = df.name.str.contains('[ғқәөұүіңһ]', case=False) | df.name.str.contains('Khujand|Dushanbe|Ashgabat|Hydrometeorological Center, Guliston')
d = df[~foreign & (df.station_aqi >= 3) & (df.age <= 150) & (df.age >= -30)].copy()
print(f'qatorlar: {len(df)} -> ishlatildi {len(d)}, stansiyalar {d.uid.nunique()}, vaqt kesimlari {d.ts_utc.nunique()}')
if len(d) < 200:
    print('DIQQAT: 200 qatordan kam, natija ishonchsiz.')

for c, n in [('model_aqi', 'CAMS us_aqi'), ('m_pm', 'PM2.5->AQI')]:
    e = d[c] - d.station_aqi
    print(f'{n}: bias {e.mean():.1f}  MAE {e.abs().mean():.1f}  corr {np.corrcoef(d[c], d.station_aqi)[0,1]:.2f}')

def cv(group):
    raw, cor = [], []
    for k in d[group].unique():
        tr, te = d[d[group] != k], d[d[group] == k]
        lr = LinearRegression().fit(tr[['m_pm']], tr.station_aqi)
        raw += list((te.m_pm - te.station_aqi).abs()); cor += list((lr.predict(te[['m_pm']]) - te.station_aqi).abs())
    return np.mean(raw), np.mean(cor)
for g in ['ts_utc', 'uid']:
    a, b = cv(g); print(f'leave-one-{g}-out MAE: xom {a:.1f} -> tuzatilgan {b:.1f}')
