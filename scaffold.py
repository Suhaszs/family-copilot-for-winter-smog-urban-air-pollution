import os

FILES = {}

# ============================================================
# ROOT
# ============================================================
FILES[".gitignore"] = """node_modules/
dist/
build/
.env
.env.local
*.log
__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/
.DS_Store
coverage/
.coverage
playwright-report/
test-results/
"""

FILES[".env.example"] = """# Copy to .env and fill in real values. NEVER commit .env
GEMINI_API_KEY=your_gemini_api_key_here
ALLOWED_ORIGIN=http://localhost:5173
"""

FILES["README.md"] = """# SmogSaathi

A GenAI-powered family smog copilot for urban air quality and severe winter smog.

**Vertical chosen:** Urban Air Quality Assistant / Severe Winter Smog (PromptWars Challenge 06).

## How it works

- A deterministic rule engine performs every calculation: CPCB AQI classification,
  cigarette-equivalent exposure, purifier CADR sizing, per-person exposure,
  cleanest-window selection, transport comparison, vulnerability scoring.
- Gemini only writes human-readable briefing text. It never produces numbers.
  Any digit in Gemini output is stripped before display.
- The API serves the plan, caches Open-Meteo responses (30-min TTL),
  rate-limits AI endpoints, and falls back to template text if Gemini is down.

## Assumptions

- AQI classification uses CPCB breakpoints (India), not US AQI.
- Cigarette-equivalent uses Berkeley Earth: 22 ug/m3 PM2.5 over 24h ~= 1 cigarette.
- Open-Meteo is the air-quality source (free, no key).
- Transport CO2 factors follow India GHG Program values.
- All exposure values are estimates, not medical measurements.

## Run tests

    cd backend
    pip install -r requirements.txt
    pytest -v

## Limitations

- Estimates only. Not a medical device. Consult a doctor for health decisions.
- Forecast accuracy depends on Open-Meteo.
"""

# ============================================================
# BACKEND
# ============================================================
FILES["backend/requirements.txt"] = """fastapi==0.115.0
uvicorn[standard]==0.32.0
httpx==0.27.2
pydantic==2.9.2
python-dotenv==1.0.1
google-generativeai==0.8.3
pytest==8.3.3
pytest-asyncio==0.24.0
"""

FILES["backend/__init__.py"] = ""

FILES["backend/rules/__init__.py"] = ""

FILES["backend/rules/aqi.py"] = '''"""CPCB AQI classification. Source: Central Pollution Control Board, India."""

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
'''

FILES["backend/rules/exposure.py"] = '''"""Cigarette-equivalent PM2.5 exposure. Source: Berkeley Earth (22 ug/m3 x 24h ~= 1 cigarette)."""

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
'''

FILES["backend/rules/purifier.py"] = '''"""Purifier sizing per AHAM: CADR >= 0.6 * room_volume_m3 * air_changes_per_hour."""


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
'''

FILES["backend/rules/window.py"] = '''"""Select cleanest and dirtiest windows from hourly PM2.5 forecast."""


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
'''

FILES["backend/rules/transport.py"] = '''"""Transport comparison: time, personal exposure, CO2. CO2 factors: India GHG Program."""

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
'''

FILES["backend/rules/vulnerability.py"] = '''"""Vulnerability scoring for family members."""


def score_member(age: int, conditions: list) -> int:
    """Return 0-100 risk score. Higher = more vulnerable."""
    score = 0
    if age < 5:
        score += 40
    elif age < 12:
        score += 20
    elif age >= 65:
        score += 35
    for c in conditions:
        if c in ("asthma", "copd"):
            score += 30
        elif c in ("heart_disease", "pregnancy"):
            score += 25
        else:
            score += 10
    return min(score, 100)
'''

FILES["backend/ai/__init__.py"] = ""

FILES["backend/ai/gemini.py"] = '''"""Gemini layer. Writes text only. All numbers come from the rule engine."""
import os
import re
import asyncio
import google.generativeai as genai

_DIGIT = re.compile(r"\\d")

SYSTEM_PROMPT = (
    "You are SmogSaathi, a calm family air-quality guide. "
    "You explain the plan the rule engine already decided. "
    "Never invent numbers, statistics, or medical claims. "
    "Never output digits. Describe impacts in words. "
    "Keep it short, warm, and actionable."
)


def _strip_digits(text: str) -> str:
    """Remove any digit so Gemini can never surface a fabricated number."""
    return _DIGIT.sub("", text)


async def generate_briefing(plan: dict, timeout: float = 10.0) -> str:
    """Return a friendly briefing. On any failure, return template text (no digits)."""
    fallback = (
        "Today the air is unhealthy for your family. Keep windows closed during peak hours, "
        "run the purifier in the room where children sleep, and move outdoor activity to the cleanest window. "
        "Small steps reduce exposure meaningfully."
    )
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return fallback
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash", system_instruction=SYSTEM_PROMPT)
        prompt = "Family plan summary: " + str(plan) + ". Write one short paragraph."
        resp = await asyncio.wait_for(
            asyncio.to_thread(model.generate_content, prompt), timeout=timeout
        )
        text = _strip_digits(resp.text or "").strip()
        return text or fallback
    except Exception:
        return fallback
'''

FILES["backend/api/__init__.py"] = ""

FILES["backend/api/ratelimit.py"] = '''"""Simple in-memory per-IP rate limiter."""
import time
from collections import defaultdict

_HITS = defaultdict(list)


def allow(ip: str, limit: int = 20, window: int = 60) -> bool:
    now = time.time()
    _HITS[ip] = [t for t in _HITS[ip] if now - t < window]
    if len(_HITS[ip]) >= limit:
        return False
    _HITS[ip].append(now)
    return True
'''

FILES["backend/api/aqi.py"] = '''"""Open-Meteo air quality client with 30-minute TTL cache."""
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
'''

FILES["backend/api/main.py"] = '''"""SmogSaathi API."""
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
    members: list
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
'''

FILES["backend/tests/__init__.py"] = ""

FILES["backend/tests/test_rules.py"] = '''from backend.rules.aqi import classify_pm25
from backend.rules.exposure import cigarette_equivalent, exposure_after_action
from backend.rules.purifier import required_cadr
from backend.rules.window import cleanest_window
from backend.rules.transport import compare_transport
from backend.rules.vulnerability import score_member


def test_aqi_boundary_60_vs_61():
    assert classify_pm25(60)["category"] == "Satisfactory"
    assert classify_pm25(61)["category"] == "Moderate"


def test_cigarette_equivalent_known_input():
    assert cigarette_equivalent([(22, 24)]) == 1.0


def test_exposure_after_action_reduces():
    base = cigarette_equivalent([(100, 24)])
    after = exposure_after_action([(100, 24)], 0.6)
    assert after < base


def test_required_cadr():
    assert required_cadr(40, 5) == 120.0


def test_cleanest_window_picks_lowest():
    hourly = [{"hour": 0, "pm25": 200}, {"hour": 1, "pm25": 180},
              {"hour": 2, "pm25": 40}, {"hour": 3, "pm25": 35}]
    r = cleanest_window(hourly, window_size=2)
    assert r["cleanest"]["start_hour"] == 2


def test_transport_ranking():
    r = compare_transport(10, 100)
    metro = next(x for x in r if x["mode"] == "metro")
    car = next(x for x in r if x["mode"] == "car")
    assert metro["co2_kg"] < car["co2_kg"]


def test_vulnerability():
    assert score_member(3, ["asthma"]) == 70
    assert score_member(30, []) == 0
'''

FILES["backend/tests/test_gemini_fallback.py"] = '''import asyncio
from backend.ai.gemini import generate_briefing


def test_fallback_when_no_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    text = asyncio.run(generate_briefing({"a": 1}))
    assert text
    assert not any(ch.isdigit() for ch in text)
'''

# ============================================================
# FRONTEND
# ============================================================
FILES["frontend/package.json"] = """{
  "name": "smogsaathi-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.3.1",
    "vite": "^5.4.0"
  }
}
"""

FILES["frontend/index.html"] = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>SmogSaathi</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
"""

FILES["frontend/src/main.jsx"] = """import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode><App /></React.StrictMode>
);
"""

FILES["frontend/src/App.jsx"] = """import { useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function App() {
  const [lat, setLat] = useState("28.61");
  const [lon, setLon] = useState("77.21");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function fetchPlan(e) {
    e.preventDefault();
    setError(""); setLoading(true);
    try {
      const r = await fetch(API + "/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lat: parseFloat(lat), lon: parseFloat(lon),
          members: [{ name: "Child", age: 6, conditions: [] }],
          room_volume_m3: 40, distance_km: 10
        })
      });
      if (!r.ok) throw new Error("API error " + r.status);
      setResult(await r.json());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main style={{ maxWidth: 640, margin: "2rem auto", fontFamily: "system-ui", padding: "0 1rem" }}>
      <h1>SmogSaathi</h1>
      <p>Family smog copilot. Every action shows its impact.</p>
      <form onSubmit={fetchPlan} aria-label="Location form">
        <label htmlFor="lat">Latitude</label>
        <input id="lat" value={lat} onChange={e => setLat(e.target.value)} />
        <label htmlFor="lon" style={{ marginLeft: 8 }}>Longitude</label>
        <input id="lon" value={lon} onChange={e => setLon(e.target.value)} />
        <button type="submit" disabled={loading} style={{ marginLeft: 8 }}>
          {loading ? "Loading..." : "Get plan"}
        </button>
      </form>
      {error && <p role="alert" style={{ color: "#b00020" }}>{error}</p>}
      {result && (
        <section aria-live="polite" style={{ marginTop: 24 }}>
          <h2>Today: {result.aqi.category}</h2>
          <p>PM2.5: {result.current_pm25} ug/m3 - {result.aqi.message}</p>
          <h3>Impact</h3>
          <p>
            Baseline exposure ~ {result.exposure.baseline_cigarettes} cigarette-equivalents.
            With windows closed and purifier on ~ {result.exposure.after_action_cigarettes}.
          </p>
          <h3>Briefing</h3>
          <p>{result.briefing}</p>
        </section>
      )}
    </main>
  );
}
"""

FILES["frontend/vite.config.js"] = """import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({ plugins: [react()] });
"""

# ============================================================
# WRITE EVERYTHING
# ============================================================
for path, content in FILES.items():
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("created " + path)

print("")
print("Done. Next steps:")
print("  cd backend")
print("  pip install -r requirements.txt")
print("  pytest -v")
print("  cd ..")
print("  uvicorn backend.api.main:app --reload")