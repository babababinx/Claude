# 🏨 Risponditore Recensioni & Sondaggi Medallia

Assistente per rispondere alle recensioni online e ai sondaggi **Medallia** nello stile
della Direzione dell'**Hotel San Giorgio, Sure Hotel Collection by Best Western** (Forlì).

L'applicazione genera una **bozza di risposta** da rileggere, personalizzare e copiare in
Medallia (o su Google, Booking, TripAdvisor…). Si "addestra" sugli esempi di risposte che
fornisci tu: più esempi inserisci, più le risposte seguiranno il tuo modo di scrivere.

> ℹ️ **Cosa significa "training" qui:** non si tratta di addestrare un modello da zero, ma
> di usare le tue risposte reali come *esempi guida* (few-shot) insieme al profilo
> dell'hotel. È il metodo più efficace e immediato per ottenere risposte nel tuo stile.

---

## 1. Cosa serve

- **Python 3.10 o superiore** installato sul computer.
- Una **chiave API di Anthropic**, da creare gratuitamente su
  [console.anthropic.com](https://console.anthropic.com/) → *Settings → API Keys*.

## 2. Installazione (una volta sola)

Apri il terminale nella cartella del progetto ed esegui:

```bash
pip install -r requirements.txt
```

## 3. Configura la chiave API

Copia il file di esempio e incolla la tua chiave:

```bash
cp .env.example .env
```

Apri il file `.env` e sostituisci `sk-ant-...` con la tua chiave.
(In alternativa puoi incollare la chiave direttamente nella barra laterale dell'app.)

## 4. Avvio dell'app

```bash
streamlit run app.py
```

Si aprirà automaticamente il browser con l'interfaccia.

---

## Come si usa

L'app ha tre schede:

### ✍️ Rispondi
1. Incolla il testo della recensione o del sondaggio.
2. (Facoltativo) Indica valutazione, piattaforma, nome dell'ospite, lingua e lunghezza.
3. Premi **Genera risposta**.
4. Rileggi, modifica se necessario e **copia la bozza in Medallia**.
5. Se la risposta ti piace, puoi salvarla come nuovo esempio di training con un clic.

> Le risposte vengono sempre scritte nella **stessa lingua della recensione** (utile per
> gli ospiti stranieri), a meno che tu non forzi una lingua specifica.

### 🎓 Esempi di training
Aggiungi le coppie **recensione → tua risposta**. Sono questi esempi a insegnare lo stile.
Consiglio: inserisci 10–20 esempi reali, includendo recensioni positive *e* negative, in
italiano e in inglese. Puoi aggiungerli a mano oppure salvandoli dalle risposte generate.

### 🏨 Profilo hotel
Contiene i dati dell'hotel, il tono di voce e le linee guida usate a ogni risposta.
**Verifica e aggiorna queste informazioni** (servizi, posizione, firma): più sono precise,
migliori sono le risposte.

---

## File del progetto

| File | A cosa serve |
|------|--------------|
| `app.py` | Interfaccia (Streamlit) |
| `responder.py` | Logica che costruisce il prompt e chiama Claude |
| `storage.py` | Lettura/scrittura dei file JSON |
| `config.py` | Impostazioni (modello, percorsi) |
| `hotel_profile.json` | Dati e tono di voce dell'hotel (modificabili dall'app) |
| `training_examples.json` | Esempi di risposte per il training |
| `.env` | La tua chiave API (non va condivisa né caricata su GitHub) |

---

## Note

- Gli esempi iniziali in `training_examples.json` sono **fittizi**: sostituiscili con risposte reali.
- Verifica nel `hotel_profile.json` i servizi indicati (es. parcheggio, palestra, colazione):
  correggi ciò che non corrisponde alla realtà attuale della struttura.
- Per ridurre i costi puoi usare un modello più economico impostando `ANTHROPIC_MODEL=claude-sonnet-4-6`
  nel file `.env`.
- Controlla **sempre** la bozza prima di pubblicarla: l'assistente aiuta, ma la voce
  ufficiale dell'hotel resta la tua.
