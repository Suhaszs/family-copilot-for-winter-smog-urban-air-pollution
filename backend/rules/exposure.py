"""Cigarette-equivalent PM2.5 exposure. Source: Berkeley Earth (22 ug/m3 x 24h ~= 1 cigarette)."""

CIGARETTE_PM25_HOURS = 22.0 * 24.0


def cigarette_equivalent(pm25_hours: list) -> float:
    """Sum of (pm25 * hours) across locations, divided by the Berkeley Earth constant."""
    total = sum(max(0.0, pm25) * max(0.0, hours) for pm25, hours in pm25_hours)
    return round(total / CIGARETTE_PM25_HOURS, 2)


def exposure_after_action(baseline: list, mitigation_factor: float) -> float:
    """Apply a mitigation factor (0..1 = fraction removed) and return new cigarette-equivalent."""
    factor = min(max(mitigation_factor, 0.0), 1.0)
    reduced = [(pm25 * (1 - factor), hours) for pm25, hours in baseline]
    return cigarette_equivalent(reduced)
