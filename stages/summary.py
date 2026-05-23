
"""
Stage 4 – Conversation Summary
"""

import json, re, time
from google import genai
from google.genai import types


SUMMARY_SYSTEM_PROMPT = """You are a conversation analyst for a customer support AI at an aesthetics clinic.

Given a full conversation transcript, qualification data, and escalation log, produce a structured summary.

YOU MUST respond with ONLY a raw JSON object — no markdown, no backticks, no explanation.

Use this exact format:
{"customer_intent": "...", "key_details": {"name": null, "treatment_interest": null, "booking_timeline": null, "prior_experience": null, "other": null}, "sop_gaps": [], "escalations": [], "sentiment_summary": "positive|neutral|negative|mixed", "recommended_next_action": "...", "session_outcome": "resolved|escalated|partial|qualified_lead"}"""


class SummaryStage:
    def __init__(self, client: genai.Client, sop: dict):
        self.client = client
        self.sop = sop

    def generate(self, history: list[dict], qualification_data: dict,
                 escalation_log: list[dict]) -> dict:
        transcript = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in history)
        prompt = (
            f"CONVERSATION TRANSCRIPT:\n{transcript}\n\n"
            f"QUALIFICATION DATA COLLECTED:\n{json.dumps(qualification_data, indent=2)}\n\n"
            f"ESCALATION LOG:\n{json.dumps(escalation_log, indent=2)}\n\n"
            f"Respond with ONLY raw JSON, no markdown or backticks."
        )

        for attempt in range(3):  
            try:
                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    config=types.GenerateContentConfig(
                        system_instruction=SUMMARY_SYSTEM_PROMPT,
                        max_output_tokens=1000,
                        temperature=0.1,
                    ),
                    contents=[types.Content(role="user", parts=[types.Part(text=prompt)])]
                )
                raw = _clean_json(response.text)
                summary = json.loads(raw)
                return {"raw": summary, "formatted": self._format(summary)}
            except Exception as e:
                err = str(e)
                if "429" in err:
                    wait = (attempt + 1) * 10 
                    print(f"\n  [INFO] Rate limited, waiting {wait}s before retry…")
                    time.sleep(wait)
                else:
                    print(f"\n  [DEBUG] Summary error: {err[:120]}")
                    break

       
        summary = _fallback_summary(history, qualification_data, escalation_log)
        return {"raw": summary, "formatted": self._format(summary)}

    @staticmethod
    def _format(s: dict) -> str:
        lines = []
        lines.append(f" CUSTOMER INTENT\n   {s.get('customer_intent', 'N/A')}")
        lines.append("")
        lines.append(" KEY DETAILS COLLECTED")
        has_details = False
        for k, v in s.get("key_details", {}).items():
            if v:
                lines.append(f"   • {k.replace('_', ' ').title()}: {v}")
                has_details = True
        if not has_details:
            lines.append("   • None captured")
        gaps = s.get("sop_gaps", [])
        if gaps:
            lines.append("")
            lines.append("  SOP GAPS IDENTIFIED")
            for g in gaps:
                lines.append(f"   • {g}")
        escalations = s.get("escalations", [])
        if escalations:
            lines.append("")
            lines.append(" ESCALATION EVENTS")
            for e in escalations:
                lines.append(f"   • {e}")
        lines.append("")
        lines.append(f" OVERALL SENTIMENT     {s.get('sentiment_summary', 'N/A').upper()}")
        lines.append(f" SESSION OUTCOME       {s.get('session_outcome', 'N/A').upper()}")
        lines.append("")
        lines.append(" RECOMMENDED NEXT ACTION")
        lines.append(f"   {s.get('recommended_next_action', 'N/A')}")
        return "\n".join(lines)


def _fallback_summary(history, qual_data, esc_log) -> dict:
    """Build a basic summary from existing data without an API call."""
    user_msgs = [m["content"] for m in history if m["role"] == "user"]
    outcome = "escalated" if esc_log else "resolved"
    return {
        "customer_intent": f"Customer enquiry covering: {', '.join(user_msgs[:3])}",
        "key_details": {
            "name": None,
            "treatment_interest": qual_data.get("treatment_interest"),
            "booking_timeline": qual_data.get("booking_timeline"),
            "prior_experience": qual_data.get("prior_experience"),
            "other": None,
        },
        "sop_gaps": [],
        "escalations": [e["reason"] for e in esc_log] if esc_log else [],
        "sentiment_summary": "negative" if esc_log else "neutral",
        "recommended_next_action": (
            f"Follow up on escalation: {esc_log[0]['reason']}" if esc_log
            else "Review conversation log and follow up if needed"
        ),
        "session_outcome": outcome,
    }


def _clean_json(text: str) -> str:
    text = text.strip()
    text = re.sub(r"```(?:json)?", "", text).replace("```", "").strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return match.group(0) if match else text




