#!/usr/bin/env python3
"""Har soatda: WAQI real stansiyalar + Open-Meteo (CAMS) model qiymatini yonma-yon yozadi.
Natija: data/obs-YYYY-MM.csv (qo'shib boriladi). Token: muhit o'zgaruvchisi WAQI_TOKEN (GitHub Secret)."""
import csv, json, os, sys, urllib.request, urllib.parse
from datetime import datetime, timezone

TOKEN = os.environ.get("WAQI_TOKEN", "").strip()
BOUNDS = os.environ.get("BOUNDS", "37.1,55.9,45.6,73.2")  # lat1,lon1,lat2,lon2 (O'zbekiston)
UA = {"User-Agent": "jahonnamo-collector/1.0"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return json.load(r)


def stations():
    j = get(f"https://api.waqi.info/map/bounds/?latlng={BOUNDS}&networks=all&token={urllib.parse.quote(TOKEN)}")
    if j.get("status") != "ok":
        raise SystemExit("WAQI xato: " + str(j)[:200])
    out = []
    for x in j["data"]:
        try:
            aqi = int(x["aqi"])
        except (ValueError, TypeError):
            continue
        st = x.get("station") or {}
        out.append({"uid": x["uid"], "name": st.get("name", ""), "lat": x["lat"], "lon": x["lon"], "aqi": aqi, "time": st.get("time", "")})
    return out


def model(pts):
    """Har nuqta uchun joriy soat: model AQI/PM2.5 va ob-havo (taxminlash uchun)."""
    lat = ",".join(f"{p['lat']:.3f}" for p in pts)
    lon = ",".join(f"{p['lon']:.3f}" for p in pts)
    aq = get(f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}&longitude={lon}&current=us_aqi,pm2_5,pm10&timezone=UTC")
    wx = get(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,wind_speed_10m,surface_pressure,cloud_cover&wind_speed_unit=ms&timezone=UTC")
    aq = aq if isinstance(aq, list) else [aq]
    wx = wx if isinstance(wx, list) else [wx]
    return aq, wx


def main():
    if not TOKEN:
        print("WAQI_TOKEN yo'q: to'xtatildi."); return
    st = stations()
    if not st:
        print("Stansiya topilmadi."); return
    aq, wx = model(st)
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0).isoformat()
    path = f"data/obs-{now[:7]}.csv"
    os.makedirs("data", exist_ok=True)
    new = not os.path.exists(path)
    cols = ["ts_utc", "uid", "name", "lat", "lon", "station_aqi", "station_time", "model_aqi", "model_pm25", "model_pm10", "temp", "rh", "wind", "pressure", "cloud"]
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(cols)
        for s, a, x in zip(st, aq, wx):
            ac, xc = (a or {}).get("current", {}), (x or {}).get("current", {})
            w.writerow([now, s["uid"], s["name"], s["lat"], s["lon"], s["aqi"], s["time"], ac.get("us_aqi"), ac.get("pm2_5"), ac.get("pm10"), xc.get("temperature_2m"), xc.get("relative_humidity_2m"), xc.get("wind_speed_10m"), xc.get("surface_pressure"), xc.get("cloud_cover")])
    print(f"{now}: {len(st)} stansiya -> {path}")


if __name__ == "__main__":
    main()
  
