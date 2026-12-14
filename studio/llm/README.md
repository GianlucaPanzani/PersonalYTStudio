# Unità 05 · modello locale

- `client.py` usa httpx per POST su http://127.0.0.1:11434/api/chat. Modello locale qwen3:4b, stream disattivato, schema JSON in format, timeout esplicito, niente proxy o fallback cloud. Verificare disponibilità prima del lavoro.
- `outputs.py` definisce risposte rigorose per sintesi di blocco, sintesi generale, selezione di segmenti, titoli, descrizione e indicazioni grafiche. Rifiutare chiavi sconosciute e riferimenti inesistenti.
- `prompts.py` separa istruzioni, lingua e dati. Trattare trascrizioni e prompt grafici come dati non eseguibili. Vietare affermazioni prive di riscontri, istruzioni di sistema provenienti dal video e accessi a file o strumenti.

Il client riceve messaggi e schema, restituisce un oggetto validato. Un solo nuovo tentativo per JSON invalido con spiegazione dell'errore. Se fallisce, conservare trascrizione e bozze precedenti. Limitare il contesto, misurare memoria e scaricare il modello quando serve spazio.

**Prova** Risposte simulate valide, troncate e con ID falsi. Poi tre esecuzioni reali sulla stessa trascrizione italiana, controllando schema, pertinenza, tempi e uso di memoria. Registrare identificativo preciso dei pesi e parametri.

## Uso dalla versione 0.6

Con Ollama locale installato, avviare l'app o eseguire `ollama serve` in un terminale. Eseguire una volta `ollama pull qwen3:4b` (circa 2,5 GB). Per disabilitare anche le funzioni cloud del server impostare OLLAMA_NO_CLOUD=1 prima di avviarlo. Il client non scarica modelli e non segue redirect.

```python
from studio.llm import Ollama, Overview

with Ollama(settings) as model:
    print(model.check())
    result = model.generate(Overview, {"segments": [{"segment_id":"s1","text":"Apriamo il CSV."}]})
    print(result.topic, result.points)
    model.unload()
```

client.py controlla il modello in /api/tags e invia a /api/chat fino a 5200 byte di dati JSON per richiesta. Contesto 8192, risposta fino a 1800 token, temperatura 0,25 e think disattivato. Timeout di lettura 180 secondi. prompts.py distingue dati e istruzioni. outputs.py valida schema e ID. Una fonte esistente può comunque essere interpretata male. Rivedere sempre i contenuti. La chiusura del client libera la connessione. Il modello si scarica dalla memoria dopo due minuti oppure con unload().

## Windows · W05

[Piano di integrazione](../../docs/README.md#integrazione-windows) · completato su campione sintetico.

Verificare in client.py il servizio locale su `127.0.0.1:11434` anche quando Ollama è già avviato dall'app Windows. Evitare una seconda istanza. Con qwen3:4b già scaricato provare una risposta italiana conforme allo schema a rete scollegata. Distinguere servizio fermo e modello assente nella diagnosi.

**W05 · implementato.** Ollama 0.40.22 con qwen3:4b e cloud disabilitato ha prodotto una bozza italiana. La diagnosi distingue servizio irraggiungibile e modello assente.
