# Closira AI Customer Support Workflow

A Python-based AI workflow that handles simulated customer support conversations for **Bloom Aesthetics Clinic**, demonstrating prompt design, multi-stage AI logic, hallucination prevention, and safe escalation.

---

## Project Structure

```
closira/
├── main.py                        # Orchestrator — runs the full 4-stage workflow
├── requirements.txt
├── prompt_design.md               # Full prompt rationale and design decisions
├── sop/
│   └── bloom_aesthetics.json      # SOP data (the AI's only knowledge source)
├── stages/
│   ├── faq.py                     # Stage 1 — FAQ answering (SOP-grounded)
│   ├── qualification.py           # Stage 2 — Lead qualification (3 questions)
│   ├── escalation.py              # Stage 3 — Escalation detection (LLM classifier)
│   └── summary.py                 # Stage 4 — Conversation summary (structured JSON)
├── utils/
│   ├── logger.py                  # Session logger → logs/<session_id>.json
│   └── sop_loader.py              # SOP file loader and validator
├── test_transcripts/
│   ├── 01_in_sop_botox_pricing.md
│   ├── 02_out_of_scope_question.md
│   ├── 03_escalation_angry_complaint.md
│   ├── 04_lead_qualification.md
│   └── 05_conversation_summary.md
└── logs/                          # Auto-created — session JSON logs written here
```

---

## Setup

### 1. Clone / download the repo

```bash
git clone  https://github.com/vibhapathak/closira
cd closira-workflow
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate      
venv\Scripts\activate         
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your Anthropic API key

Create a `.env` file in the project root:

```
GEMINI_API_KEY=AIZA-...
```

Or export it in your shell:

```bash
export GEMINI_API_KEY=AIZA-...


## Running the Workflow

```bash
python main.py
```

The CLI will greet you and begin the conversation. Type your messages and press Enter.

### Special commands (during conversation)

| Command | Effect |
|---|---|
| `summary` | Generate and print the session summary immediately |
| `quit` or `exit` | End the conversation and trigger summary |
| `Ctrl+C` | Also exits gracefully |

---

## What Happens at Each Stage

| Stage | Trigger | What it does |
|---|---|---|
| **Stage 1 – FAQ** | Every user message | Answers from SOP only. Emits `OUT_OF_SCOPE` if it can't answer. |
| **Stage 2 – Qualification** | After first successful FAQ answer | Appends one qualification question per turn (treatment interest → timeline → prior experience). Extracts answers. |
| **Stage 3 – Escalation** | Every user message (runs first) | Detects anger, complaints, medical questions, pricing negotiation, explicit human request. Immediate handoff if triggered. |
| **Stage 4 – Summary** | On `summary`, `exit`, or auto-escalation | Produces structured summary: intent, key details, SOP gaps, escalations, next action. |

---

## Session Logs

Each conversation is saved to `logs/<session_id>.json`. The log includes:
- Full turn-by-turn transcript
- Escalation events with timestamps and reasons
- Structured session summary

---

## SOP Data

The AI's knowledge is defined entirely in `sop/bloom_aesthetics.json`. To adapt the workflow for a different business:

1. Replace or extend the JSON with your own business data
2. The FAQ and summary stages will automatically work with the new SOP
3. No prompt changes required for a different SMB — the SOP is injected at runtime

---

## Trade-offs and Known Limitations

| Area | Trade-off / Limitation |
|---|---|
| **Latency** | Each turn makes 2–3 API calls (escalation check + FAQ + optional qualification extraction). Latency ~2–4s per turn on average. In production, escalation and FAQ could be parallelised. |
| **Qualification ordering** | Questions are asked in a fixed order. In a real product, question selection would be adaptive based on what the customer has already volunteered. |
| **No persistent state** | Session state lives in memory only. A production system would persist conversation history to a database. |
| **Single SOP file** | Only one SOP file is supported per session. Multi-location or multi-brand support would require a file-selection layer. |
| **Escalation is terminal** | Once escalated, the AI ends the conversation. In production, the AI could stay in a "monitoring" mode while a human takes over. |
| **No authentication** | The CLI has no customer identity layer. A production deployment would link the session to a CRM contact record. |
| **Model cost** | Using `gemini 2.5 flash` for all calls. A production deployment might use a smaller/cheaper model for the escalation classifier. |