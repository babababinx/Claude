"""Lettura/scrittura del profilo hotel e degli esempi di training (file JSON)."""

import json
from typing import Any

from config import HOTEL_PROFILE_PATH, TRAINING_EXAMPLES_PATH


def load_hotel_profile() -> dict[str, Any]:
    with open(HOTEL_PROFILE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_hotel_profile(profile: dict[str, Any]) -> None:
    with open(HOTEL_PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)


def load_training_examples() -> list[dict[str, Any]]:
    if not TRAINING_EXAMPLES_PATH.exists():
        return []
    with open(TRAINING_EXAMPLES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_training_examples(examples: list[dict[str, Any]]) -> None:
    with open(TRAINING_EXAMPLES_PATH, "w", encoding="utf-8") as f:
        json.dump(examples, f, ensure_ascii=False, indent=2)


def add_training_example(example: dict[str, Any]) -> list[dict[str, Any]]:
    """Aggiunge un esempio e restituisce la lista aggiornata."""
    examples = load_training_examples()
    examples.append(example)
    save_training_examples(examples)
    return examples


def delete_training_example(example_id: str) -> list[dict[str, Any]]:
    examples = [e for e in load_training_examples() if e.get("id") != example_id]
    save_training_examples(examples)
    return examples
