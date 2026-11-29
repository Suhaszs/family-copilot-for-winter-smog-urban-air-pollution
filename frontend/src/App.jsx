import { useState } from "react";
import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

const AQI_COLORS = {
  Good: "#2e7d32",
  Satisfactory: "#7cb342",
  Moderate: "#f9a825",
  Poor: "#ef6c00",
  "Very Poor": "#c62828",
  Severe: "#6a1b9a",
};

export default function App() {
  const [lat, setLat] = useState("28.61");
  const [lon, setLon] = useState("77.21");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function fetchPlan(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const r = await fetch(API + "/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lat: parseFloat(lat),
          lon: parseFloat(lon),
          members: [
            { name: "Child", age: 6, conditions: [] },
            { name: "Grandpa", age: 70, conditions: ["asthma"] },
          ],
          room_volume_m3: 40,
          distance_km: 10,
        }),
      });
      if (!r.ok) throw new Error("API error " + r.status);
      setResult(await r.json());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const aqiColor = result ? AQI_COLORS[result.aqi.category] || "#333" : "#333";

  return (
    <div className="page">
      <header className="hero">
        <h1>SmogSaathi</h1>
        <p className="tagline">
          Your family's air-quality copilot. Every action shows its impact.
        </p>
      </header>

      <form className="location-form" onSubmit={fetchPlan} aria-label="Location">
        <div className="field">
          <label htmlFor="lat">Latitude</label>
          <input
            id="lat"
            value={lat}
            onChange={(e) => setLat(e.target.value)}
            inputMode="decimal"
          />
        </div>
        <div className="field">
          <label htmlFor="lon">Longitude</label>
          <input
            id="lon"
            value={lon}
            onChange={(e) => setLon(e.target.value)}
            inputMode="decimal"
          />
        </div>
        <button type="submit" disabled={loading} className="cta">
          {loading ? "Checking air…" : "Get today's plan"}
        </button>
      </form>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {result && (
        <main className="results" aria-live="polite">
          <section className="aqi-card" style={{ borderColor: aqiColor }}>
            <div className="aqi-badge" style={{ background: aqiColor }}>
              {result.aqi.category}
            </div>
            <div className="aqi-details">
              <p className="aqi-headline">
                PM2.5 <strong>{result.current_pm25}</strong> µg/m³ · AQI{" "}
                <strong>{result.aqi.aqi}</strong>
              </p>
              <p className="aqi-message">{result.aqi.message}</p>
            </div>
          </section>

          <section className="impact-card">
            <h2>Today's exposure</h2>
            <div className="impact-row">
              <div className="impact-block">
                <span className="impact-number">
                  {result.exposure.baseline_cigarettes}
                </span>
                <span className="impact-label">
                  cigarette-equivalents
                  <br />
                  <em>if you do nothing</em>
                </span>
              </div>
              <span className="arrow" aria-hidden="true">
                →
              </span>
              <div className="impact-block after">
                <span className="impact-number">
                  {result.exposure.after_action_cigarettes}
                </span>
                <span className="impact-label">
                  cigarette-equivalents
                  <br />
                  <em>with the actions below</em>
                </span>
              </div>
            </div>
          </section>

          <div className="action-grid">
            <section className="action-card">
              <h3>Indoors</h3>
              <ul>
                <li>
                  Run a purifier rated at least{" "}
                  <strong>{result.purifier.required_cadr_m3h} m³/h</strong> CADR
                  ({result.purifier.tier}).
                </li>
                <li>Keep windows shut {result.windows.dirtiest.start_hour}:00–{result.windows.dirtiest.end_hour}:00 (dirtiest hours).</li>
                <li>Skip incense and mosquito coils indoors today.</li>
              </ul>
            </section>

            <section className="action-card">
              <h3>Outdoors</h3>
              <ul>
                <li>
                  Cleanest window:{" "}
                  <strong>
                    {result.windows.cleanest.start_hour}:00–
                    {result.windows.cleanest.end_hour}:00
                  </strong>{" "}
                  ({result.windows.cleanest.avg_pm25} µg/m³).
                </li>
                <li>Shift walks and school runs into that window.</li>
                <li>Children and elders stay indoors during peak hours.</li>
              </ul>
            </section>

            <section className="action-card">
              <h3>Commute</h3>
              <table className="transport">
                <thead>
                  <tr>
                    <th>Mode</th>
                    <th>CO₂</th>
                    <th>Exposure</th>
                  </tr>
                </thead>
                <tbody>
                  {result.transport.map((t) => (
                    <tr key={t.mode}>
                      <td>{t.mode.replace("_", " ")}</td>
                      <td>{t.co2_kg} kg</td>
                      <td>{t.personal_pm25} µg/m³</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          </div>

          <section className="briefing-card">
            <h3>Today's briefing</h3>
            <p>{result.briefing}</p>
          </section>

          <p className="disclaimer">
            Estimates only. Not a medical device. Consult a doctor for health
            decisions.
          </p>
        </main>
      )}
    </div>
  );
}