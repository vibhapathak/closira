"""
Stage 2 – Lead Qualification
"""

import json, re
from google import genai
from google.genai import types


QUALIFICATION_QUESTIONS = [
    {"id": "treatment_interest", "extract_key": "treatment_interest",
     "question": "To help me point you in the right direction — which treatment are you most interested in? (e.g. Botox, fillers, or a general consultation) 💆"},
    {"id": "timeline", "extract_key": "booking_timeline",
     "question": "Are you looking to book something soon, or are you still in the research phase?"},
    {"id": "first_time", "extract_key": "prior_experience",
     "question": "Have you had aesthetic treatments before, or would this be your first time? 😊"},
]

EXTRACTION_SYSTEM_PROMPT = """You are a data extraction assistant.
Extract the customer's answer to the qualification question from the conversation.
Respond with ONLY a raw JSON object — no markdown, no backticks.
Example: {"treatment_interest": "Botox"}
If the answer is unclear, use null as the value."""


class QualificationStage:
    def __init__(self, client: genai.Client, sop: dict):
        self.client = client
        self.sop = sop
        self._asked = set()
        self._pending_id = None

    def run(self, user_message: str, history: list[dict], collected: dict) -> dict:
        result = {"question": None, "collected": {}, "complete": False}

        if self._pending_id is not None:
            q_def = next(q for q in QUALIFICATION_QUESTIONS if q["id"] == self._pending_id)
            extracted = self._extract_answer(q_def["extract_key"], history[-4:])
            if extracted:
                result["collected"] = extracted
            self._pending_id = None

        next_q = self._next_question()
        if next_q:
            result["question"] = next_q["question"]
            self._asked.add(next_q["id"])
            self._pending_id = next_q["id"]

        all_asked    = len(self._asked) >= len(QUALIFICATION_QUESTIONS)
        all_answered = len(collected) + len(result["collected"]) >= len(QUALIFICATION_QUESTIONS)
        result["complete"] = all_asked and all_answered
        return result

    def _next_question(self):
        for q in QUALIFICATION_QUESTIONS:
            if q["id"] not in self._asked:
                return q
        return None

    def _extract_answer(self, field_key: str, recent_history: list) -> dict:
        context = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in recent_history)
        prompt  = (
            f"Conversation:\n{context}\n\n"
            f"Extract the value for field '{field_key}'. "
            f"Respond ONLY with raw JSON: {{\"{field_key}\": \"answer or null\"}}"
        )
        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                config=types.GenerateContentConfig(
                    system_instruction=EXTRACTION_SYSTEM_PROMPT,
                    max_output_tokens=200, temperature=0.0,
                ),
                contents=[types.Content(role="user", parts=[types.Part(text=prompt)])]
            )
            return json.loads(_clean_json(response.text))
        except Exception:
            return {}


def _clean_json(text: str) -> str:
    text = text.strip()
    text = re.sub(r"```(?:json)?", "", text).replace("```", "").strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return match.group(0) if match else text