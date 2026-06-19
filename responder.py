"""Logica di generazione della risposta a una recensione, basata su Claude.

Il "training" qui non è un fine-tuning del modello: usiamo gli esempi di risposte
che fornisci tu (review -> risposta) come esempi few-shot, insieme al profilo
dell'hotel e alle linee guida di tono. In questo modo il modello impara a
rispondere nello stile della Direzione dell'Hotel San Giorgio.
"""

from __future__ import annotations

from typing import Any

from config import DEFAULT_MODEL, MAX_TRAINING_EXAMPLES

LINGUE = {
    "auto": "la stessa lingua della recensione",
    "it": "italiano",
    "en": "inglese",
    "de": "tedesco",
    "fr": "francese",
    "es": "spagnolo",
}

LUNGHEZZE = {
    "auto": "proporzionata alla lunghezza della recensione",
    "breve": "breve e concisa (2-3 frasi)",
    "media": "di media lunghezza (un paragrafo)",
    "lunga": "articolata (due paragrafi)",
}


def _rating_label(rating: int | None) -> str:
    if rating is None:
        return "non indicata"
    return f"{rating}/5"


def build_system_prompt(profile: dict[str, Any]) -> str:
    """Costruisce il system prompt a partire dal profilo dell'hotel."""
    punti = "\n".join(f"- {p}" for p in profile.get("punti_di_forza", []))
    tono = "\n".join(f"- {t}" for t in profile.get("tono_di_voce", []))
    linee = "\n".join(f"- {l}" for l in profile.get("linee_guida_risposta", []))

    return f"""Sei l'assistente della Direzione dell'hotel «{profile.get('nome')}», un hotel \
{profile.get('stelle')} stelle a {profile.get('citta')} ({profile.get('paese')}).
Il tuo compito è scrivere le risposte ufficiali alle recensioni e ai sondaggi degli ospiti \
(es. Google, Booking, TripAdvisor, sondaggi Medallia), nello stile della Direzione.

INFORMAZIONI SULL'HOTEL
- Nome: {profile.get('nome')}
- Posizione: {profile.get('posizione')}
- Numero camere: {profile.get('numero_camere')}
- Clientela tipica: {profile.get('clientela_tipica')}
- Punti di forza:
{punti}

TONO DI VOCE
{tono}

LINEE GUIDA PER LE RISPOSTE
{linee}

REGOLE FONDAMENTALI
- Scrivi SOLO il testo della risposta da pubblicare, senza titoli, senza commenti tuoi, \
senza virgolette attorno alla risposta e senza spiegazioni del tipo "Ecco la risposta:".
- Non inventare servizi, numeri o dettagli non presenti nelle informazioni qui sopra.
- Rispetta sempre la firma indicata dall'utente nella richiesta.
- Imita lo stile, la struttura e il registro degli ESEMPI che ti vengono forniti: sono \
risposte reali scritte dalla Direzione e rappresentano il modello da seguire."""


def _select_examples(
    examples: list[dict[str, Any]],
    review_language: str,
    rating: int | None,
    limit: int = MAX_TRAINING_EXAMPLES,
) -> list[dict[str, Any]]:
    """Seleziona gli esempi più pertinenti (stessa lingua e rating simile prima)."""

    def score(ex: dict[str, Any]) -> tuple:
        same_lang = (
            review_language != "auto"
            and ex.get("lingua", "").lower() == review_language.lower()
        )
        close_rating = (
            rating is not None
            and ex.get("rating") is not None
            and abs(int(ex["rating"]) - int(rating)) <= 1
        )
        # Ordine decrescente: prima stessa lingua, poi rating simile.
        return (same_lang, close_rating)

    ordered = sorted(examples, key=score, reverse=True)
    return ordered[:limit]


def _format_review_block(
    review: str,
    rating: int | None,
    piattaforma: str | None,
    nome_ospite: str | None,
) -> str:
    righe = []
    if piattaforma:
        righe.append(f"Piattaforma: {piattaforma}")
    righe.append(f"Valutazione: {_rating_label(rating)}")
    if nome_ospite:
        righe.append(f"Nome ospite: {nome_ospite}")
    righe.append("")
    righe.append("Recensione:")
    righe.append(review.strip())
    return "\n".join(righe)


def build_messages(
    profile: dict[str, Any],
    examples: list[dict[str, Any]],
    review: str,
    rating: int | None,
    piattaforma: str | None,
    nome_ospite: str | None,
    lingua: str,
    lunghezza: str,
    istruzioni_extra: str | None,
) -> list[dict[str, Any]]:
    """Crea l'elenco di messaggi few-shot + recensione corrente."""
    messages: list[dict[str, Any]] = []

    selected = _select_examples(examples, lingua, rating)
    for ex in selected:
        messages.append(
            {
                "role": "user",
                "content": _format_review_block(
                    ex.get("recensione", ""),
                    ex.get("rating"),
                    ex.get("piattaforma"),
                    None,
                ),
            }
        )
        messages.append({"role": "assistant", "content": ex.get("risposta", "").strip()})

    # Istruzioni finali + recensione corrente.
    firma = profile.get("firma", "")
    lingua_desc = LINGUE.get(lingua, LINGUE["auto"])
    lunghezza_desc = LUNGHEZZE.get(lunghezza, LUNGHEZZE["auto"])

    indicazioni = [
        f"Lingua della risposta: {lingua_desc}.",
        f"Lunghezza: {lunghezza_desc}.",
        f"Concludi con questa firma esatta:\n{firma}",
    ]
    if istruzioni_extra and istruzioni_extra.strip():
        indicazioni.append(f"Indicazioni aggiuntive: {istruzioni_extra.strip()}")

    user_content = (
        _format_review_block(review, rating, piattaforma, nome_ospite)
        + "\n\n---\n"
        + "\n".join(indicazioni)
        + "\n\nScrivi ora la risposta da pubblicare."
    )
    messages.append({"role": "user", "content": user_content})
    return messages


def generate_reply(
    *,
    api_key: str,
    profile: dict[str, Any],
    examples: list[dict[str, Any]],
    review: str,
    rating: int | None = None,
    piattaforma: str | None = None,
    nome_ospite: str | None = None,
    lingua: str = "auto",
    lunghezza: str = "auto",
    istruzioni_extra: str | None = None,
    model: str = DEFAULT_MODEL,
) -> str:
    """Genera la risposta a una recensione e restituisce il testo."""
    if not review or not review.strip():
        raise ValueError("Il testo della recensione è vuoto.")

    import anthropic  # import ritardato: così il modulo è usabile anche senza il pacchetto

    client = anthropic.Anthropic(api_key=api_key)
    system_prompt = build_system_prompt(profile)
    messages = build_messages(
        profile=profile,
        examples=examples,
        review=review,
        rating=rating,
        piattaforma=piattaforma,
        nome_ospite=nome_ospite,
        lingua=lingua,
        lunghezza=lunghezza,
        istruzioni_extra=istruzioni_extra,
    )

    response = client.messages.create(
        model=model,
        max_tokens=2000,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium"},
        system=system_prompt,
        messages=messages,
    )

    parts = [block.text for block in response.content if block.type == "text"]
    return "\n".join(p for p in parts if p).strip()
