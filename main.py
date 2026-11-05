# main.py

from pathlib import Path

import ticket_loader
import load_taxonomy as taxonomy
import classifier

if __name__ == "__main__":
    script_path = Path(__file__).parent
    tickets = ticket_loader.load_tickets(script_path / "data" / "tickets_dev.jsonl")
    categories, urgency_levels = taxonomy.load_taxonomy()
    ticket = tickets[0]
    prompt = classifier.build_prompt(ticket, categories, urgency_levels)
    print(prompt)
    
    print("Here is the agent's response:")
    response = classifier.classify(ticket, categories, urgency_levels)
    print(str(response))
    print("All done!")