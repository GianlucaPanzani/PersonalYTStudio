# Unità 06 · testi pronti per YouTube

- `chunking.py` suddivide per segmenti interi entro il contesto disponibile, riservando spazio alle istruzioni e alla risposta. Conserva gli ID originali nei riassunti intermedi.
- `generate.py` chiede al client LLM punti principali con prove, breve descrizione in italiano, cinque titoli diversi e paragrafi con ID del primo segmento. Nessun timestamp generato dal modello. Per video lunghi aggregare prima le sintesi dei blocchi.
- `chapters.py` risolve ID in tempi della trascrizione, ordina e converte a secondi interi per difetto. Fare iniziare il primo capitolo a zero. Unire sezioni troppo corte e controllare anche la durata dell'ultima. Se restano meno di tre capitoli sensati, omettere il blocco e spiegare perché. Sotto 30 secondi non è possibile soddisfare le regole.
- `formatting.py` calcola la fine di ogni intervallo dall'inizio successivo o dalla durata. Formatta MM:SS o HH:MM:SS. Per gli appunti usare solo gli inizi come nell'[esempio](../../docs/CONTRATTI.md). Eliminare titoli duplicati e verificare lunghezza e leggibilità.

Esempio di istruzione editoriale al modello: «Indica il segmento che sostiene ciascuna proposta. Usa termini effettivamente presenti nel video. Evita promesse di risultati, cifre o confronti non documentati». Se il video non sostiene cinque varianti, restituire le valide con un avviso.

**Prova** Validare tempi anche dopo modifiche manuali. Coprire 29, 30 e 31 secondi, ultimo capitolo di 9 secondi, riferimenti errati e confine di un'ora. Controllare che la rigenerazione dei titoli non cancelli una descrizione modificata.

## Uso dalla versione 0.7

```python
from studio.llm import Ollama
from studio.editorial import generate, clipboard, intervals, regenerate_titles

with Ollama(settings) as model:
    draft = generate(model, transcript, video.duration_ms)
    print(draft.titles, draft.warnings)
    print(intervals(draft, video.duration_ms))
    print(clipboard(draft, video.duration_ms))
    # Facoltativo, conserva il riepilogo e i capitoli già modificati
    updated = regenerate_titles(model, transcript, draft)
```

Gli intervalli sono triple di inizio e fine in ms e testo. Per modifiche manuali ricostruire un Draft validato tramite Draft.model_validate sui dati del modulo, quindi chiamare clipboard per validare i tempi. Nessun accesso diretto agli appunti. La copia dal browser arriverà nella fase 11.

chunking.py conserva segmenti interi entro 4900 byte di JSON per blocco. Se un singolo segmento eccede il limite, o le sintesi non riducono la dimensione, si interrompe con un errore esplicito. generate.py segnala titoli mancanti e parole lunghe, sigle o numeri assenti dal parlato. Questo controllo lessicale può segnalare sinonimi e non verifica il significato. chapters.py accorpa intervalli brevi nel precedente e conserva solo gli inizi realmente ricavati dai segmenti. formatting.py usa solo i tempi iniziali per la copia. I risultati richiedono revisione.

Dalla versione 0.14, se ci sono da tre a trenta gruppi di segmenti separati da intervalli di almeno dieci secondi, si integrano gli inizi mancanti con il testo dei segmenti. Un avviso invita a verificare le etichette derivate dalle pause. I tempi sono sempre soggetti alla durata minima e alla verifica prima della copia. Una pausa è soltanto un indizio di cambio di tema.

## Windows · W05

[Piano di integrazione](../../docs/README.md#integrazione-windows) · completato su campione sintetico.

Ripetere le prove di formatting.py e chapters.py con accenti, apostrofi e righe LF e CRLF. Confrontare titoli, riferimenti ai segmenti e tempi con gli stessi esempi della suite. Verificare in W06 che il testo incollato nel Blocco note conservi paragrafi e capitoli.

**W05 · implementato.** La copia normalizza CRLF e LF prima di unire riepilogo e capitoli. Verificati accenti e apostrofi.

## Sintesi e richieste separate

Anche per una trascrizione breve, `summarize` ricava tema, obiettivo, passaggi con ID e conclusione. Per le trascrizioni lunghe riduce prima i singoli blocchi. La sintesi è interna. La descrizione pubblicabile resta in `draft.summary`.

`generate` chiede separatamente titoli, descrizione e capitoli. Per i capitoli aggiunge fino a 30 estratti con tempi reali, privilegiando i passaggi della sintesi e le pause. Se la durata è ignota o inferiore a 30 secondi evita la richiesta dei capitoli. La coda conserva la sintesi in `results` per trascrizione, versione della sintesi e modello Ollama. Cambiando sezione o rigenerando la bozza può riutilizzarla. Svuotando la cache si elimina anche la sintesi.
