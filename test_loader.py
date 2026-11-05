# Test Loader
# Reads tickets in and prints them out

import json
from pathlib import Path

script_dir = Path(__file__).parent
file_path = script_dir / "data" / "tickets_dev.jsonl"

with open(file_path, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line: # Skips blank lines
            continue;
        try:
            record = json.loads(line)
            print(record)
        except json.JSONDecodeError as e:
            print(f"Bad line: {e}")
    
print("All Done!")