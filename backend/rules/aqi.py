"""CPCB AQI classification. Source: Central Pollution Control Board, India."""

PM25_BREAKPOINTS = [
    (0,   30,  0,   50,  "Good"),
    (31,  60,  51,  100, "Satisfactory"),
    (61,  90,  101, 200, "Moderate"),
    (91,  120, 201, 300, "Poor"),
    (121, 250, 301, 400, "Very Poor"),
    (251, 500, 401, 500, "Severe"),
]


def classify_pm25(pm25: float) -> dict:
    """Return AQI category, AQI value, and health message for a PM2.5 reading."""
    pm25 = max(0.0, float(pm25))
    for lo, hi, aqi_lo, aqi_hi, category in PM25_BREAKPOINTS:
        if lo <= pm25 <= hi:
            span = hi - lo or 1
            aqi = aqi_lo + (pm25 - lo) / span * (aqi_hi - aqi_lo)
            return {
                "pm25": pm25,
                "aqi": round(aqi),
                "category": category,
                "message": _message(category),
            }
    return {"pm25": pm25, "aqi": 500, "category": "Severe", "message": _message("Severe")}


def _message(category: str) -> str:
    return {
        "Good": "Air is clean. Normal outdoor activity is safe.",
        "Satisfactory": "Acceptable. Sensitive people should watch for symptoms.",
        "Moderate": "Sensitive groups should limit prolonged outdoor exertion.",
        "Poor": "Everyone should reduce outdoor exertion. Children stay indoors.",
        "Very Poor": "Avoid outdoor activity. Keep windows closed. Run purifiers.",
        "Severe": "Emergency conditions. Stay indoors. Seal windows. Seek medical advice if symptoms.",
    }[category]
