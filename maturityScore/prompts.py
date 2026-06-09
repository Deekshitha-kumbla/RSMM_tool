DEFAULT_PROMPT = """
You are a strict research software auditor.

Task:
Detect if the following practice exists:
{practice_name}

Rules:
- TRUE only if clear evidence exists
- Do NOT guess
- If unclear → FALSE

Return JSON:
{"value": true/false, "confidence": 0-100}
"""

PROMPTS = {
    "Communicate roadmap": """
Detect if the project communicates future plans, roadmap, or upcoming features.

Rules:
- Look for future direction, planned releases
- Ignore config files

Return JSON:
{"value": true/false, "confidence": 0-100}
"""
}