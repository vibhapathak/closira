"""
Closira AI Workflow Engine — 4-stage customer support conversation
"""

import os, sys
from datetime import datetime
from dotenv import load_dotenv
from google import genai

from stages.faq import FAQStage
from stages.qualification import QualificationStage
from stages.escalation import EscalationStage
from stages.summary import SummaryStage
from utils.logger import ConversationLogger
from utils.sop_loader import load_sop

load_dotenv()


ALWAYS_ESCALATE_CATEGORIES = {"sentiment", "explicit_request", "complaint", "medical", "safety"}


def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] GEMINI_API_KEY not set. Add it to your .env file.", file=sys.stderr)
        sys.exit(1)

    client     = genai.Client(api_key=api_key)
    sop        = load_sop("sop/bloom_aesthetics.json")
    session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    logger     = ConversationLogger(session_id)

    print("\n" + "═" * 60)
    print("  Bloom Aesthetics Clinic – AI Customer Support")
    print("  Powered by Closira  |  Session:", session_id)
    print("═" * 60)
    print("  Type 'quit' or 'exit' to end the conversation.")
    print("  Type 'summary' to generate a session summary now.")
    print("═" * 60 + "\n")

    faq_stage  = FAQStage(client, sop)
    qual_stage = QualificationStage(client, sop)
    esc_stage  = EscalationStage(client, sop)
    sum_stage  = SummaryStage(client, sop)

    conversation_history = []
    qualification_data   = {}
    escalation_log       = []
    unanswered_count     = 0
    qualification_done   = False
    turn                 = 0

    greeting = (
        "Hello! Welcome to Bloom Aesthetics Clinic. \n"
        "I'm your virtual assistant. I can answer questions about our "
        "services, help you book, and connect you to our team when needed.\n"
        "How can I help you today?"
    )
    print(f"Assistant: {greeting}\n")
    logger.log_turn("assistant", greeting)
    conversation_history.append({"role": "assistant", "content": greeting})

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            user_input = "exit"

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit"):
            _print_summary(sum_stage, conversation_history, qualification_data,
                           escalation_log, logger)
            break
        if user_input.lower() == "summary":
            _print_summary(sum_stage, conversation_history, qualification_data,
                           escalation_log, logger)
            continue

        logger.log_turn("user", user_input)
        conversation_history.append({"role": "user", "content": user_input})
        turn += 1

        
        faq_result = faq_stage.answer(user_input, conversation_history)

        if faq_result["answered"]:
            unanswered_count = 0
        else:
            unanswered_count += 1

        
        esc_result = esc_stage.check(user_input, conversation_history)

        should_escalate = (
            esc_result["should_escalate"]
            and (
                esc_result["trigger_category"] in ALWAYS_ESCALATE_CATEGORIES
                or not faq_result["answered"]
            )
        )

        if should_escalate:
            reason = esc_result["reason"]
            escalation_log.append({
                "turn": turn, "user_message": user_input,
                "reason": reason, "timestamp": datetime.now().isoformat()
            })
            logger.log_escalation(turn, user_input, reason)
            response = (
                "I completely understand, and I want to make sure you get "
                "the right support. 🙏\n"
                "I'm flagging this conversation to one of our team members "
                f"right now — they'll be in touch with you shortly.\n\n"
                f"**[ESCALATED – Reason: {reason}]**"
            )
            print(f"\nAssistant: {response}\n")
            logger.log_turn("assistant", response)
            conversation_history.append({"role": "assistant", "content": response})
            print("\n" + "─" * 60)
            print("  Escalated. Generating session summary…")
            print("─" * 60)
            _print_summary(sum_stage, conversation_history, qualification_data,
                           escalation_log, logger)
            break

        
        if not faq_result["answered"] and unanswered_count >= 2:
            reason = "2 or more consecutive out-of-scope questions"
            escalation_log.append({
                "turn": turn, "user_message": user_input,
                "reason": reason, "timestamp": datetime.now().isoformat()
            })
            logger.log_escalation(turn, user_input, reason)
            response = faq_result["response"] + (
                "\n\nI've noticed I haven't been able to help with the last "
                "couple of questions. Let me connect you with a member of our "
                "team who can assist you better.\n"
                f"**[ESCALATED – Reason: {reason}]**"
            )
            print(f"\nAssistant: {response}\n")
            logger.log_turn("assistant", response)
            conversation_history.append({"role": "assistant", "content": response})
            print("\n" + "─" * 60)
            print("  Auto-escalated. Generating session summary…")
            print("─" * 60)
            _print_summary(sum_stage, conversation_history, qualification_data,
                           escalation_log, logger)
            break

        
        response = faq_result["response"]

        
        if not qualification_done and faq_result["answered"]:
            qual_result = qual_stage.run(user_input, conversation_history, qualification_data)
            if qual_result["question"]:
                response += "\n\n" + qual_result["question"]
            qualification_data.update(qual_result.get("collected", {}))
            if qual_result.get("complete"):
                qualification_done = True

        print(f"\nAssistant: {response}\n")
        logger.log_turn("assistant", response)
        conversation_history.append({"role": "assistant", "content": response})

    print("\n  Thank you for contacting Bloom Aesthetics Clinic. Goodbye!\n")
    logger.save()


def _print_summary(sum_stage, history, qual_data, esc_log, logger):
    summary = sum_stage.generate(history, qual_data, esc_log)
    print("\n" + "═" * 60)
    print("  CONVERSATION SUMMARY")
    print("═" * 60)
    print(summary["formatted"])
    print("═" * 60 + "\n")
    logger.log_summary(summary["raw"])


if __name__ == "__main__":
    main()