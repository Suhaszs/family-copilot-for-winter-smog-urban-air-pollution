"""Purifier sizing per AHAM: CADR >= 0.6 * room_volume_m3 * air_changes_per_hour."""


def required_cadr(room_volume_m3: float, air_changes_per_hour: float = 5.0) -> float:
    """Return required CADR (m3/h) for a room."""
    return round(0.6 * max(0.0, room_volume_m3) * max(0.0, air_changes_per_hour), 1)


def recommend_purifier(room_volume_m3: float) -> dict:
    cadr = required_cadr(room_volume_m3)
    if cadr < 150:
        tier = "small (bedroom)"
    elif cadr < 300:
        tier = "medium (living room)"
    else:
        tier = "large (open plan)"
    return {"required_cadr_m3h": cadr, "tier": tier}
