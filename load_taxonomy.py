# Loads the taxonomy from the yaml file and saves the catagories and priorities in memory

from pathlib import Path
import yaml
from pydantic import BaseModel
from typing import List

class Category(BaseModel):
    id: str
    name: str
    description: str
    examples: List[str] = []
    kb_articles: List[str] = []
    owner_team: str = ""
    
    def __str__(self) -> str:
        examples = ", ".join(self.examples) if self.examples else "--"
        return (
            f"[{self.id}] {self.name}\n"
            f"  Description: {self.description}\n"
            f"  Examples: {examples}\n"
            f"  Owner: {self.owner_team}"
        )
    
    def to_prompt_line(self) -> str:
        return f"- {self.id}: {self.name} -- {self.description}"

class UrgencyLevel(BaseModel):
    id: str
    rank: int
    definition: str
    examples: List[str] = []
    target_first_response: str = ""
    
    def __str__(self) -> str:
        examples = ", ".join(self.examples) if self.examples else "--"
        return (
            f"[{self.id.upper()}] (rank {self.rank})\n"
            f"  {self.definition}\n"
            f"  Examples: {examples}\n"
            f"  Target: {self.target_first_response}"
        )
    
    def to_prompt_line(self) -> str:
        return f"- {self.id}: {self.definition}"

def load_taxonomy() -> tuple[list[Category], list[UrgencyLevel]]:
    script_path = Path(__file__).parent
    file_path = script_path / "data" / "taxonomy.yaml"

    with open(file_path, "r", encoding="utf-8") as f:
        taxonomy = yaml.safe_load(f)

    categories = [Category(**c) for c in taxonomy["categories"]]
    urgency_levels = [UrgencyLevel(**u) for u in taxonomy["urgency_levels"]]
    
    return (categories, urgency_levels)

if __name__ == "__main__":
    categories, urgency_levels = load_taxonomy();
    print("=== CATEGORIES ===")
    for category in categories:
        print(str(category))

    print("\n")
    print("=== URGENCY LEVELS ===")
    for urgency_level in urgency_levels:
        print(str(urgency_level))