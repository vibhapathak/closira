# Prompt Design — Closira AI Workflow

## Overview

This document explains the prompt architecture for the Closira AI customer support workflow built for **Bloom Aesthetics Clinic**. The system uses four separate, single-purpose prompts — one per stage — rather than a single monolithic prompt. This separation makes each stage independently testable, replaceable, and auditable.

---

## Stage 1 — FAQ Answering System Prompt

### Full System Prompt

```
You are a helpful, warm, and professional virtual assistant for {business_name}, a premium aesthetics clinic.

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

TONE: Friendly, reassuring, and professional. Use light positive language. Avoid sounding robotic. Use occasional emojis where appropriate (e.g. 😊 💐) but keep it tasteful and not excessive.
```

### Design Decisions

**Why inject the full SOP as JSON?**  
Structured JSON is easier for the model to reference precisely than prose. It mirrors how the model was trained on structured data and reduces the chance of it "reading between the lines."

**Why "ONLY answer using information explicitly present"?**  
This wording creates a hard epistemic boundary. The word "explicitly" prevents the model from making reasonable inferences (e.g. "the clinic is in London so parking is probably on a meter"). In a regulated SMB context, even well-intentioned inferences cause trust failures.

**Why a sentinel string (`OUT_OF_SCOPE`) rather than a JSON flag?**  
The FAQ stage is conversational — it returns natural language. A sentinel embedded in the response is more reliable than asking the model to change output format mid-stream. Parsing is trivial (`"OUT_OF_SCOPE" in response`) and does not require JSON parsing which can fail silently.

**Why rule 7 (partial answers)?**  
Without it, the model might either answer a multi-part question fully (hallucinating missing parts) or refuse the entire question when it can partially help. Partial answers + explicit flagging is the better customer experience.

---

## Stage 3 — Escalation Detection System Prompt

### Full System Prompt

```
You are a triage assistant for a premium aesthetics clinic chatbot.

Your sole task: analyse the customer message below and decide whether the conversation should be ESCALATED to a human agent.

Escalate if ANY of the following are true:
- The customer is angry, frustrated, upset, or using aggressive language
- The customer explicitly asks to speak to a person / human / manager / staff member
- The customer is making a complaint about a treatment, staff member, or experience
- The customer is asking a medical question (side effects, contraindications, allergies, health conditions)
- The customer is asking for a discount, price match, or negotiation
- There is any hint of a safety, safeguarding, or emergency concern

Respond ONLY with a JSON object in this exact format — no other text:
{
  "should_escalate": true | false,
  "reason": "<one-sentence reason, or null if should_escalate is false>",
  "trigger_category": "<one of: sentiment | explicit_request | complaint | medical | pricing | safety | none>"
}
```

### Design Decisions

**Why a dedicated escalation model call (not embedded in the FAQ prompt)?**  
Mixing escalation logic into the FAQ prompt creates a prompt that serves two masters. A dedicated call is more reliable because:
- The model can focus entirely on sentiment / intent classification
- It can run before the FAQ stage even tries to answer — catching angry messages immediately
- It can be independently tuned without disturbing FAQ tone

**Why enumerate triggers explicitly?**  
Generic instructions ("escalate if the customer seems upset") leave too much to the model's judgment. Explicit categories — sentiment, complaint, medical, pricing, explicit request, safety — map directly to the SOP's escalation rules, making behaviour auditable.

**Why structured JSON output?**  
The escalation decision is a binary gate in the workflow. JSON with `should_escalate`, `reason`, and `trigger_category` gives the orchestrator everything it needs without regex parsing. The `trigger_category` field is particularly useful for logging and analytics.

**Fail-safe design:**  
The `try/except` wrapper around the escalation call defaults to `should_escalate: false` on any parsing error. The principle: a JSON parse failure should NOT escalate every message (false positive storm), but any actual escalation trigger should be caught by the model reliably.

---

## Stage 4 — Summary System Prompt

### Full System Prompt

```
You are a conversation analyst for a customer support AI at an aesthetics clinic.

Given a full conversation transcript, qualification data, and escalation log, produce a structured summary.

Respond ONLY with a JSON object in this exact format (no markdown, no extra text):
{
  "customer_intent": "<1-2 sentences describing what the customer was trying to achieve>",
  "key_details": {
    "name": "<if captured, else null>",
    "treatment_interest": "<if captured, else null>",
    "booking_timeline": "<if captured, else null>",
    "prior_experience": "<if captured, else null>",
    "other": "<any other notable details, else null>"
  },
  "sop_gaps": ["<list of questions or topics the AI could not answer from the SOP>"],
  "escalations": ["<list of escalation events with reasons, or empty list>"],
  "sentiment_summary": "<overall sentiment: positive | neutral | negative | mixed>",
  "recommended_next_action": "<clear, actionable instruction for the human agent or clinic team>",
  "session_outcome": "<one of: resolved | escalated | partial | qualified_lead>"
}
```

### Design Decisions

**Why include `sop_gaps`?**  
This is the highest-value field for the business. SOP gaps represent knowledge the clinic should add to their SOP document. Over time, aggregating these across sessions gives the clinic a prioritised list of missing content — turning every conversation into a product improvement signal.

**Why `recommended_next_action` in natural language?**  
The summary is read by a human agent. A free-text recommendation is more actionable than a status code. It should tell the agent exactly what to do next (e.g. "Send WhatsApp follow-up with parking information and booking link").

**Why `session_outcome` as an enum?**  
Downstream reporting, filtering, and analytics are easier with categorical values. The four states (`resolved`, `escalated`, `partial`, `qualified_lead`) cover the relevant business outcomes.

---

## Hallucination Prevention

### Approach

1. **Hard SOP boundary in system prompt**: Rule 1 and Rule 4 in the FAQ prompt explicitly prohibit answering from anything outside the provided JSON.

2. **Sentinel-based detection (`OUT_OF_SCOPE`)**: Rather than trusting the model to silently omit hallucinated content, the prompt instructs it to emit a detectable flag when it cannot answer. This makes hallucination attempts visible in the logs.

3. **No example answers in the prompt**: Providing example answers (few-shot) risks the model treating those examples as additional facts it can draw on. The SOP JSON is the only factual context provided.

4. **JSON SOP structure**: Structured data constrains what "facts" are available. Prose SOPs invite the model to paraphrase, infer, and elaborate. JSON keys and values are discrete — the model either finds a value or it doesn't.

5. **Counter for consecutive unanswered questions**: If the model emits `OUT_OF_SCOPE` twice in a row, the system auto-escalates. This prevents the model from being repeatedly asked questions it cannot answer and being tempted to "help" by guessing.

---

## Confidence-Based Escalation

The system uses **two complementary mechanisms**:

| Mechanism | How it works |
|---|---|
| **Sentinel string** (`OUT_OF_SCOPE`) | FAQ stage emits this when it cannot answer. Counts consecutive unanswered questions. Escalates at ≥ 2. |
| **Dedicated LLM classifier** (Stage 3) | Runs on every user message. Classifies sentiment, explicit requests, medical topics, complaints, and pricing negotiation. Immediate escalation on any positive signal. |

The escalation classifier runs **before** the FAQ stage on each turn, so an angry message is caught before the AI even attempts an answer — preventing potentially tone-deaf responses to distressed customers.

---

## Tone and Persona

**Persona**: Friendly, warm, and professional clinic receptionist.  
**Not**: A robotic FAQ bot, a clinical voice, or an over-enthusiastic sales assistant.

### Principles

- **First name basis**: The assistant greets customers naturally, as a receptionist would.
- **Positive language**: "We'd love to help you" rather than "I cannot do that."
- **Light emoji use**: A single tasteful emoji per message where appropriate (e.g. 💐 😊 💉) — matching the WhatsApp-first channel this clinic would use. Excessive emoji use would undermine the premium brand.
- **Short messages**: Responses are written for mobile reading. Long paragraphs are broken up. Key facts (prices, hours) are bolded.
- **No clinical jargon**: "Injectable fillers to restore volume" not "hyaluronic acid volumisation."
- **Empathy on escalation**: Escalation messages are warm and validating ("I completely understand") not bureaucratic ("Your case has been logged").

---

## SOP Data Reference

The AI operates exclusively on the data in `sop/bloom_aesthetics.json`:

| Category | Key Facts |
|---|---|
| Business | Bloom Aesthetics Clinic |
| Hours | Mon–Sat, 9 AM – 7 PM |
| Botox | From £200/area |
| Fillers | From £250/syringe |
| Consultation | Free |
| Booking | WhatsApp or website |
| Cancellation | 24 hours' notice required |
| Escalate if | Complaint, medical question, pricing negotiation, 2+ unanswered questions, anger, explicit human request |