"""Module: connectors. Real Data Connectors (Sec 5.15) + GIS Mapping (Sec 5.16).
Public API is importable from app.modules.connectors; cross-module calls use public functions only.
"""
from __future__ import annotations
from typing import Any

def nasa_power_url(lat, lon, start="20230101", end="20231231", parameters="ALLSKY_SFC_SW_DWN,WS10M,T2M"):
    return f"https://power.larc.nasa.gov/api/temporal/daily/point?parameters={parameters}&community=RE&longitude={lon}&latitude={lat}&start={start}&end={end}&format=JSON"
def pvgis_url(lat, lon, peak_kw=1000, loss_pct=14):
    return f"https://re.jrc.ec.europa.eu/api/v5_2/PVcalc?lat={lat}&lon={lon}&peakpower={peak_kw}&loss={loss_pct}&outputformat=json"
def gis_geojson(name, lat, lon, resource="solar", transmission_km=10.0):
    import math as _m
    ring = []
    for k in range(16):
        a = 2*_m.pi*k/16; ring.append([lon + 0.09*_m.cos(a), lat + 0.06*_m.sin(a)])
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"name": name, "resource": resource, "transmission_km": transmission_km},
         "geometry": {"type": "Point", "coordinates": [lon, lat]}},
        {"type": "Feature", "properties": {"name": f"{resource} resource zone"},
         "geometry": {"type": "Polygon", "coordinates": [ring]}}]}

