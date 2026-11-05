# main.py

from pathlib import Path

import ticket_loader
import load_taxonomy as taxonomy
import classifier
import time

if __name__ == "__main__":
    script_path = Path(__file__).parent
    tickets = ticket_loader.load_tickets(script_path / "data" / "tickets_dev.jsonl")
    categories, urgency_levels = taxonomy.load_taxonomy()
    for ticket in tickets:
        print("Ticket: "+str(ticket.id))
        prompt = classifier.build_prompt(ticket, categories, urgency_levels)
        response = classifier.classify(ticket, categories, urgency_levels)
        print("Here is the agent's response:")
        print(str(response))
        print("\n")
        print("=== CORRECT LABELS ===")
        print(str(ticket.labels))
        time.sleep(6)
    print("All done!")