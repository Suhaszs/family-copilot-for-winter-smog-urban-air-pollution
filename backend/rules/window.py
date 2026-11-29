"""Select cleanest and dirtiest windows from hourly PM2.5 forecast."""


def cleanest_window(hourly: list, window_size: int = 2) -> dict:
    """hourly: [{'hour': int, 'pm25': float}, ...]. Return best and worst contiguous window."""
    if not hourly:
        return {}
    best, worst = None, None
    for i in range(len(hourly) - window_size + 1):
        chunk = hourly[i:i + window_size]
        avg = sum(h["pm25"] for h in chunk) / len(chunk)
        entry = {"start_hour": chunk[0]["hour"], "end_hour": chunk[-1]["hour"], "avg_pm25": round(avg, 1)}
        if best is None or avg < best["avg_pm25"]:
            best = entry
        if worst is None or avg > worst["avg_pm25"]:
            worst = entry
    return {"cleanest": best, "dirtiest": worst}
