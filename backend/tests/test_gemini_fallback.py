import asyncio
from backend.ai.gemini import generate_briefing


def test_fallback_when_no_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    text = asyncio.run(generate_briefing({"a": 1}))
    assert text
    assert not any(ch.isdigit() for ch in text)
