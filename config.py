"""Percorsi e costanti condivise dell'applicazione."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

HOTEL_PROFILE_PATH = BASE_DIR / "hotel_profile.json"
TRAINING_EXAMPLES_PATH = BASE_DIR / "training_examples.json"

# Modello Claude usato per generare le risposte.
# claude-opus-4-8 è il modello più capace; per ridurre i costi si può usare
# "claude-sonnet-4-6" impostando la variabile d'ambiente ANTHROPIC_MODEL.
DEFAULT_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-8")

# Numero massimo di esempi di training inseriti nel prompt per ogni richiesta.
# Selezioniamo i più pertinenti per non rendere il prompt troppo lungo.
MAX_TRAINING_EXAMPLES = 10
