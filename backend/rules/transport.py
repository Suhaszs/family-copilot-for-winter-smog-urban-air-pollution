"""Transport comparison: time, personal exposure, CO2. CO2 factors: India GHG Program."""

CO2_FACTORS = {"car": 0.171, "two_wheeler": 0.103, "metro": 0.041, "bus": 0.068, "walk": 0.0}
EXPOSURE_FACTORS = {"car": 0.7, "two_wheeler": 1.3, "metro": 0.4, "bus": 0.8, "walk": 1.0}


def compare_transport(distance_km: float, ambient_pm25: float, modes: list = None) -> list:
    modes = modes or ["car", "two_wheeler", "metro", "bus"]
    out = []
    for m in modes:
        out.append({
            "mode": m,
            "co2_kg": round(distance_km * CO2_FACTORS.get(m, 0.0), 3),
            "personal_pm25": round(ambient_pm25 * EXPOSURE_FACTORS.get(m, 1.0), 1),
        })
    return out
