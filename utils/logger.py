"""
Conversation Logger
Writes a structured log of the full session (turns, escalations, summary)
to logs/<session_id>.json for audit and review.
"""

import json
import os
from datetime import datetime


class ConversationLogger:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.log_dir = "logs"
        os.makedirs(self.log_dir, exist_ok=True)
        self.data = {
            "session_id": session_id,
            "started_at": datetime.now().isoformat(),
            "turns": [],
            "escalations": [],
            "summary": None,
        }

    def log_turn(self, role: str, content: str):
        self.data["turns"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })

    def log_escalation(self, turn: int, user_message: str, reason: str):
        self.data["escalations"].append({
            "turn": turn,
            "user_message": user_message,
            "reason": reason,
            "timestamp": datetime.now().isoformat(),
        })
        print(f"\n  [LOG] Escalation recorded at turn {turn}: {reason}")

    def log_summary(self, summary: dict):
        self.data["summary"] = summary
        self.data["ended_at"] = datetime.now().isoformat()

    def save(self):
        path = os.path.join(self.log_dir, f"{self.session_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        print(f"  [LOG] Session saved to {path}")