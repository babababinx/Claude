"""Risponditore di recensioni e sondaggi Medallia — Hotel San Giorgio Forlì.

Avvio:  streamlit run app.py
"""

import os
import uuid

import streamlit as st
from dotenv import load_dotenv

from config import DEFAULT_MODEL
from responder import LINGUE, LUNGHEZZE, generate_reply
from storage import (
    add_training_example,
    delete_training_example,
    load_hotel_profile,
    load_training_examples,
    save_hotel_profile,
)

load_dotenv()

st.set_page_config(
    page_title="Risponditore Recensioni — Hotel San Giorgio",
    page_icon="🏨",
    layout="wide",
)


def get_api_key() -> str | None:
    """Ordine: variabile d'ambiente -> segreti Streamlit -> input in sidebar."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        try:
            key = st.secrets.get("ANTHROPIC_API_KEY")  # type: ignore[attr-defined]
        except Exception:
            key = None
    if not key:
        key = st.session_state.get("api_key")
    return key


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Impostazioni")

    if not (os.environ.get("ANTHROPIC_API_KEY")):
        st.session_state["api_key"] = st.text_input(
            "Chiave API Anthropic",
            type="password",
            value=st.session_state.get("api_key", ""),
            help="Si ottiene su console.anthropic.com. In alternativa salvala nel file .env.",
        )
    else:
        st.success("Chiave API caricata dall'ambiente (.env).")

    st.caption(f"Modello in uso: `{DEFAULT_MODEL}`")
    st.divider()
    st.markdown(
        "**Come funziona il training**\n\n"
        "Nella scheda *Esempi di training* incolla le risposte che fornisci di solito "
        "agli ospiti. Più esempi inserisci, più le risposte generate seguiranno il tuo stile."
    )


st.title("🏨 Risponditore Recensioni & Sondaggi Medallia")
st.caption("Hotel San Giorgio, Sure Hotel Collection by Best Western — Forlì")

tab_rispondi, tab_training, tab_profilo = st.tabs(
    ["✍️ Rispondi", "🎓 Esempi di training", "🏨 Profilo hotel"]
)

# ----------------------------------------------------------------------------
# TAB 1 — Rispondi
# ----------------------------------------------------------------------------
with tab_rispondi:
    examples = load_training_examples()
    profile = load_hotel_profile()

    st.info(
        f"Esempi di training caricati: **{len(examples)}**. "
        "Incolla qui la recensione o il sondaggio e genera una bozza di risposta da copiare in Medallia."
    )

    col_in, col_out = st.columns(2)

    with col_in:
        review = st.text_area(
            "Testo della recensione / sondaggio",
            height=220,
            placeholder="Incolla qui il testo lasciato dall'ospite…",
        )
        c1, c2 = st.columns(2)
        with c1:
            rating = st.selectbox(
                "Valutazione",
                options=["—", 1, 2, 3, 4, 5],
                index=0,
                help="Lascia su '—' se non è indicata.",
            )
            piattaforma = st.selectbox(
                "Piattaforma",
                options=["", "Google", "Booking", "TripAdvisor", "Medallia", "Expedia", "Altro"],
            )
        with c2:
            nome_ospite = st.text_input("Nome dell'ospite (opzionale)")
            lingua = st.selectbox(
                "Lingua della risposta",
                options=list(LINGUE.keys()),
                format_func=lambda k: {
                    "auto": "Automatica (come la recensione)",
                    "it": "Italiano",
                    "en": "Inglese",
                    "de": "Tedesco",
                    "fr": "Francese",
                    "es": "Spagnolo",
                }[k],
            )
        lunghezza = st.selectbox(
            "Lunghezza",
            options=list(LUNGHEZZE.keys()),
            format_func=lambda k: {
                "auto": "Automatica",
                "breve": "Breve",
                "media": "Media",
                "lunga": "Lunga",
            }[k],
        )
        istruzioni_extra = st.text_input(
            "Indicazioni aggiuntive (opzionale)",
            placeholder="Es. 'offri uno sconto per il prossimo soggiorno', 'firma a nome di Maria'…",
        )
        genera = st.button("✨ Genera risposta", type="primary", use_container_width=True)

    with col_out:
        if genera:
            api_key = get_api_key()
            if not api_key:
                st.error("Inserisci prima la chiave API Anthropic nella barra laterale.")
            elif not review.strip():
                st.warning("Incolla il testo della recensione.")
            else:
                with st.spinner("Sto scrivendo la risposta…"):
                    try:
                        reply = generate_reply(
                            api_key=api_key,
                            profile=profile,
                            examples=examples,
                            review=review,
                            rating=None if rating == "—" else int(rating),
                            piattaforma=piattaforma or None,
                            nome_ospite=nome_ospite or None,
                            lingua=lingua,
                            lunghezza=lunghezza,
                            istruzioni_extra=istruzioni_extra or None,
                        )
                        st.session_state["last_reply"] = reply
                    except Exception as e:  # noqa: BLE001
                        st.error(f"Errore durante la generazione: {e}")

        if st.session_state.get("last_reply"):
            st.text_area(
                "Risposta generata (copia e incolla in Medallia)",
                value=st.session_state["last_reply"],
                height=420,
            )
            st.caption(
                "Rileggi e personalizza sempre la bozza prima di pubblicarla. "
                "Se ti soddisfa, puoi salvarla come nuovo esempio di training qui sotto."
            )
            if st.button("💾 Salva come esempio di training"):
                add_training_example(
                    {
                        "id": str(uuid.uuid4())[:8],
                        "lingua": lingua if lingua != "auto" else "",
                        "rating": None if rating == "—" else int(rating),
                        "piattaforma": piattaforma or "",
                        "recensione": review.strip(),
                        "risposta": st.session_state["last_reply"],
                        "note": "Aggiunto dalla risposta generata.",
                    }
                )
                st.success("Esempio salvato. Migliorerà le risposte future.")

# ----------------------------------------------------------------------------
# TAB 2 — Esempi di training
# ----------------------------------------------------------------------------
with tab_training:
    st.subheader("Esempi che insegnano il tuo stile")
    st.markdown(
        "Aggiungi coppie **recensione → tua risposta**. Sono questi esempi a 'addestrare' "
        "l'assistente a rispondere come fai tu."
    )

    with st.form("nuovo_esempio", clear_on_submit=True):
        st.markdown("**➕ Aggiungi un nuovo esempio**")
        c1, c2, c3 = st.columns(3)
        with c1:
            ex_lingua = st.selectbox(
                "Lingua", ["it", "en", "de", "fr", "es", ""], index=0
            )
        with c2:
            ex_rating = st.selectbox("Valutazione", ["—", 1, 2, 3, 4, 5], index=0)
        with c3:
            ex_piattaforma = st.text_input("Piattaforma", placeholder="Google, Booking…")
        ex_recensione = st.text_area("Recensione dell'ospite", height=120)
        ex_risposta = st.text_area("La tua risposta (quella che pubblicheresti)", height=160)
        submitted = st.form_submit_button("Aggiungi esempio", type="primary")
        if submitted:
            if not ex_recensione.strip() or not ex_risposta.strip():
                st.warning("Compila sia la recensione che la risposta.")
            else:
                add_training_example(
                    {
                        "id": str(uuid.uuid4())[:8],
                        "lingua": ex_lingua,
                        "rating": None if ex_rating == "—" else int(ex_rating),
                        "piattaforma": ex_piattaforma,
                        "recensione": ex_recensione.strip(),
                        "risposta": ex_risposta.strip(),
                        "note": "",
                    }
                )
                st.success("Esempio aggiunto.")
                st.rerun()

    st.divider()
    examples = load_training_examples()
    st.markdown(f"**📚 Esempi salvati ({len(examples)})**")
    if not examples:
        st.info("Nessun esempio ancora. Aggiungine almeno qualcuno per risultati migliori.")
    for ex in examples:
        rating_txt = ex.get("rating") if ex.get("rating") is not None else "—"
        title = f"[{ex.get('lingua', '?')}] {rating_txt}/5 · {ex.get('piattaforma') or 'n/d'}"
        with st.expander(title):
            st.markdown("**Recensione:**")
            st.write(ex.get("recensione", ""))
            st.markdown("**Risposta:**")
            st.write(ex.get("risposta", ""))
            if ex.get("note"):
                st.caption(ex["note"])
            if st.button("🗑️ Elimina", key=f"del-{ex.get('id')}"):
                delete_training_example(ex.get("id"))
                st.rerun()

# ----------------------------------------------------------------------------
# TAB 3 — Profilo hotel
# ----------------------------------------------------------------------------
with tab_profilo:
    st.subheader("Profilo dell'hotel e tono di voce")
    st.markdown(
        "Queste informazioni vengono inserite nel prompt a ogni risposta. "
        "Tienile aggiornate e precise."
    )
    profile = load_hotel_profile()

    nome = st.text_input("Nome hotel", value=profile.get("nome", ""))
    citta = st.text_input("Città", value=profile.get("citta", ""))
    posizione = st.text_area("Posizione", value=profile.get("posizione", ""), height=80)
    clientela = st.text_area(
        "Clientela tipica", value=profile.get("clientela_tipica", ""), height=80
    )
    punti = st.text_area(
        "Punti di forza (uno per riga)",
        value="\n".join(profile.get("punti_di_forza", [])),
        height=160,
    )
    tono = st.text_area(
        "Tono di voce (uno per riga)",
        value="\n".join(profile.get("tono_di_voce", [])),
        height=160,
    )
    linee = st.text_area(
        "Linee guida per le risposte (una per riga)",
        value="\n".join(profile.get("linee_guida_risposta", [])),
        height=200,
    )
    firma = st.text_area("Firma", value=profile.get("firma", ""), height=100)

    if st.button("💾 Salva profilo", type="primary"):
        profile.update(
            {
                "nome": nome,
                "citta": citta,
                "posizione": posizione,
                "clientela_tipica": clientela,
                "punti_di_forza": [r.strip() for r in punti.splitlines() if r.strip()],
                "tono_di_voce": [r.strip() for r in tono.splitlines() if r.strip()],
                "linee_guida_risposta": [r.strip() for r in linee.splitlines() if r.strip()],
                "firma": firma,
            }
        )
        save_hotel_profile(profile)
        st.success("Profilo salvato.")
