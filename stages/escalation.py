"""
Stage 3 – Escalation Detection
"""

import json
import re
import time
from google import genai
from google.genai import types


ESCALATION_SYSTEM_PROMPT = """You are a triage assistant for a premium aesthetics clinic chatbot.

Analyse the customer message and decide whether to ESCALATE to a human agent.

Escalate if ANY are true:
- customer angry/frustrated/aggressive
- asks for a human/manager/person
- complaint about staff/treatment
- medical question
- safety/emergency concern
- customer explicitly asks for a discount, price match, or negotiation
- do NOT escalate for standard pricing questions (e.g. "how much does X cost?")


Return ONLY raw JSON:

{"should_escalate":true,"reason":"one sentence","trigger_category":"sentiment"}

trigger_category:
sentiment
explicit_request
complaint
medical
pricing
safety
none
"""

INSTANT_ESCALATE_KEYWORDS = [
    "unhappy",
    "complaint",
    "complain",
    "angry",
    "furious",
    "disgusted",
    "speak to",
    "talk to",
    "human",
    "manager",
    "supervisor",
    "person",
    "side effect",
    "allergic",
    "allergy",
    "pregnant",
    "medical",
    "discount",
    "cheaper",
    "negotiate",
    "price match",
    "emergency",
    "hurt",
    "pain",
    "reaction",
]


class EscalationStage:

    def __init__(self, client: genai.Client, sop: dict):
        self.client = client
        self.sop = sop

    def check(self, user_message: str, history: list[dict]) -> dict:

        msg = user_message.lower()

       
        for kw in INSTANT_ESCALATE_KEYWORDS:
            if kw in msg:
                return {
                    "should_escalate": True,
                    "reason": f"keyword match: {kw}",
                    "trigger_category": _categorise(kw)
                }

        recent = history[-4:] if len(history) > 4 else history

        context = "\n".join([
            f"{m['role'].upper()}: {m['content']}"
            for m in recent
        ])

        prompt = f"""
Conversation:

{context}

Latest message:
{user_message}

Return ONLY raw JSON
"""

        MAX_RETRIES = 3

        for attempt in range(MAX_RETRIES):

            try:

                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    config=types.GenerateContentConfig(
                        system_instruction=ESCALATION_SYSTEM_PROMPT,
                        temperature=0,
                        max_output_tokens=200
                    ),
                    contents=prompt
                )

                raw = _clean_json(response.text)

                data = json.loads(raw)

                return {
                    "should_escalate":
                    bool(data.get("should_escalate", False)),

                    "reason":
                    data.get("reason"),

                    "trigger_category":
                    data.get("trigger_category", "none")
                }

            except Exception as e:

                err = str(e)

                print(f"\n[DEBUG] attempt {attempt+1}: {err[:120]}")

                if "429" in err:

                    wait = 2 ** attempt

                    print(
                        f"[DEBUG] quota hit. waiting {wait}s..."
                    )

                    time.sleep(wait)

                    continue

                break

        print("\n[DEBUG] Gemini unavailable. Using fallback.")

        return fallback_classifier(user_message)


def fallback_classifier(msg):

    msg = msg.lower()

    angry = [
        "terrible",
        "awful",
        "bad service",
        "frustrated",
        "angry"
    ]

    medical = [
        "allergy",
        "pregnant",
        "reaction",
        "side effect",
        "pain"
    ]

    for x in angry:
        if x in msg:
            return {
                "should_escalate": True,
                "reason": "negative sentiment fallback",
                "trigger_category": "complaint"
            }

    for x in medical:
        if x in msg:
            return {
                "should_escalate": True,
                "reason": "medical fallback",
                "trigger_category": "medical"
            }

    return {
        "should_escalate": False,
        "reason": None,
        "trigger_category": "none"
    }


def _categorise(keyword):

    if keyword in [
        "complaint",
        "complain",
        "angry",
        "furious",
        "unhappy"
    ]:
        return "complaint"

    if keyword in [
        "human",
        "manager",
        "person",
        "supervisor"
    ]:
        return "explicit_request"

    if keyword in [
        "allergy",
        "medical",
        "pregnant",
        "side effect"
    ]:
        return "medical"

    if keyword in [
        "discount",
        "cheaper",
        "price match"
    ]:
        return "pricing"

    if keyword in [
        "pain",
        "reaction",
        "emergency"
    ]:
        return "safety"

    return "sentiment"


def _clean_json(text):

    text = text.strip()

    text = re.sub(
        r"```(?:json)?",
        "",
        text
    )

    text = text.replace(
        "```",
        ""
    )

    match = re.search(
        r"\{.*\}",
        text,
        re.DOTALL
    )

    return match.group(0) if match else text