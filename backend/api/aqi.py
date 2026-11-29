"""Open-Meteo air quality client with 30-minute TTL cache."""
import time
import httpx

_CACHE = {}
_TTL = 30 * 60


async def fetch_aqi(lat: float, lon: float) -> dict:
    key = (round(lat, 3), round(lon, 3))
    now = time.time()
    if key in _CACHE and now - _CACHE[key]["ts"] < _TTL:
        return _CACHE[key]["data"]
    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        "?latitude=" + str(lat) + "&longitude=" + str(lon) +
        "&hourly=pm2_5&forecast_days=2&timezone=auto"
    )
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.get(url)
        r.raise_for_status()
        data = r.json()
    _CACHE[key] = {"ts": now, "data": data}
    return data
