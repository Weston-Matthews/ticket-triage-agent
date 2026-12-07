# Reads tickets in and prints them out

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
import json
from pathlib import Path

@dataclass
class TicketLabels:
    # These are the answers, don't feed them to the agent
    category: str
    urgency: str
    is_bug: bool
    needs_human: bool
    relevant_kb_ids: List[str] = field(default_factory=list)
    expected_reply_points: List[str] = field(default_factory=list)
    
    def __str__(self) -> str:
        return (
            f"Category: {self.category}\n"
            f"Urgency: {self.urgency}\n"
            f"Is a Bug: {self.is_bug}\n"
            f"Needs a Human: {self.needs_human}\n"
            f"Expected reply points: {self.expected_reply_points}"
        )

@dataclass
class Ticket:
    id: str
    subject: str
    body: str
    customer_plan: str
    channel: str
    created_at: str
    labels: Optional[TicketLabels] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Ticket":
        labels_data = data.get("labels")
        labels = TicketLabels(**labels_data) if labels_data else None
        return cls(
            id=data["id"],
            subject=data["subject"],
            body=data["body"],
            customer_plan=data["customer_plan"],
            channel=data["channel"],
            created_at=data["created_at"],
            labels=labels,
        )
    
    def to_prompt(self) -> str:
        return (
            f"Ticket ID: {self.id}\n"
            f"Plan: {self.customer_plan}\n"
            f"Channel: {self.channel}\n"
            f"Subject: {self.subject}\n"
            f"Body: \n"
            f"{self.body.strip()}"
        )
    
    def __str__(self) -> str:
        return self.to_prompt()

def load_tickets(path: str | Path) -> List[Ticket]:
    tickets = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                tickets.append(Ticket.from_dict(data))
            except json.JSONDecodeError as e:
                print(f"Bad line: {e}")
    return tickets

if __name__ == "__main__":
    script_dir = Path(__file__).parent
    file_path = script_dir / "data" / "tickets_dev.jsonl"
    tickets = load_tickets(file_path)
    
    print("=== TICKETS ===")
    for ticket in tickets:
        print(str(ticket))
