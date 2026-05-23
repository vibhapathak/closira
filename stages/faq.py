"""
Stage 1 – FAQ Answering
Answers customer questions strictly from the SOP.
"""

import json
from google import genai
from google.genai import types


SYSTEM_PROMPT = """You are a helpful, warm, and professional virtual assistant for {business_name}, a premium aesthetics clinic.

YOUR KNOWLEDGE BASE (the ONLY source you may use):
{sop_json}

STRICT RULES — you must follow these without exception:
1. ONLY answer using information explicitly present in the knowledge base above.
2. If a question asks for information NOT in the knowledge base, do NOT guess, infer, or make up an answer.
3. If you cannot answer from the knowledge base, respond with the EXACT phrase "OUT_OF_SCOPE" on its own line at the end of your message, followed by a brief, polite apology explaining you don't have that information and that the customer can speak to the team.
4. Never fabricate prices, times, staff names, medical advice, or any factual detail.
5. Keep responses concise, warm, and professional — suitable for a WhatsApp or web chat context.
6. Do not use jargon or overly clinical language.
7. If the question is partially answerable, answer the parts you can from the SOP and flag the rest as out of scope.

TONE: Friendly, reassuring, and professional. Use light positive language. Avoid sounding robotic. Use occasional emojis where appropriate (e.g. 😊 💐) but keep it tasteful and not excessive."""


class FAQStage:
    def __init__(self, client: genai.Client, sop: dict):
        self.client = client
        self.sop = sop
        self.business_name = sop["business"]["name"]
        self.system_prompt = SYSTEM_PROMPT.format(
            business_name=self.business_name,
            sop_json=json.dumps(sop, indent=2)
        )

    def answer(self, user_message: str, history: list[dict]) -> dict:
       
        contents = _history_to_contents(history)

        response = self.client.models.generate_content(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(
                system_instruction=self.system_prompt,
                max_output_tokens=1000,
                temperature=0.2,
            ),
            contents=contents,
        )

        raw_text = response.text.strip()

        if "OUT_OF_SCOPE" in raw_text:
            clean = raw_text.replace("OUT_OF_SCOPE", "").strip()
            return {"answered": False, "response": clean, "raw_response": raw_text}

        return {"answered": True, "response": raw_text, "raw_response": raw_text}


def _history_to_contents(history: list[dict]) -> list:
    """Convert [{role, content}] to Gemini contents format."""
    contents = []
    for msg in history:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(types.Content(
            role=role,
            parts=[types.Part(text=msg["content"])]
        ))
    return contents