"""Gemini layer. Writes text only. All numbers come from the rule engine."""
import os
import re
import asyncio
import google.generativeai as genai

_DIGIT = re.compile(r"\d")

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
