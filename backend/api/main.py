"""SmogSaathi API."""
import os
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.rules.aqi import classify_pm25
from backend.rules.exposure import cigarette_equivalent
from backend.rules.purifier import recommend_purifier
from backend.rules.window import cleanest_window
from backend.rules.transport import compare_transport
from backend.rules.vulnerability import score_member
from backend.ai.gemini import generate_briefing
from backend.api.aqi import fetch_aqi
from backend.api import ratelimit

load_dotenv()

app = FastAPI(title="SmogSaathi")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("ALLOWED_ORIGIN", "http://localhost:5173")],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Member(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    age: int = Field(ge=0, le=120)
    conditions: list = Field(default_factory=list)


class PlanRequest(BaseModel):
    lat: float
    lon: float
    members: list[Member]
    room_volume_m3: float = Field(default=40.0, gt=0)
    distance_km: float = Field(default=10.0, ge=0)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/plan")
async def plan(req: PlanRequest, request: Request):
    ip = request.client.host if request.client else "unknown"
    if not ratelimit.allow(ip, limit=30, window=60):
        raise HTTPException(status_code=429, detail="Too many requests")

    data = await fetch_aqi(req.lat, req.lon)
    hourly = [
        {"hour": i, "pm25": v}
        for i, v in enumerate(data.get("hourly", {}).get("pm2_5", [])[:24])
        if v is not None
    ]
    current_pm25 = hourly[0]["pm25"] if hourly else 0.0

    aqi = classify_pm25(current_pm25)
    windows = cleanest_window(hourly)
    purifier = recommend_purifier(req.room_volume_m3)
    transport = compare_transport(req.distance_km, current_pm25)
    baseline = cigarette_equivalent([(current_pm25, 24)])
    mitigated = cigarette_equivalent([(current_pm25 * 0.6, 24)])

    members = [
        {**m.model_dump(), "risk": score_member(m.age, m.conditions)}
        for m in req.members
    ]

    result = {
        "current_pm25": current_pm25,
        "aqi": aqi,
        "windows": windows,
        "purifier": purifier,
        "transport": transport,
        "exposure": {"baseline_cigarettes": baseline, "after_action_cigarettes": mitigated},
        "members": members,
    }

    if ratelimit.allow(ip + ":ai", limit=10, window=60):
        result["briefing"] = await generate_briefing(result)
    else:
        result["briefing"] = "Plan ready. Review the actions below."
    return result
