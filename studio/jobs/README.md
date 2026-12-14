# Unità 08 · lavori e cache

- `store.py` usa sqlite3 nella cache. Tabelle jobs (id, asset_id, version, task, state, stage, updated_at, result_key, error_code) e artifacts (key, kind, relative_path, created_at). Inizializzare schema versionato e transazioni brevi.
- `queue.py` fornisce submit, status e cancel. Un esecutore per lavori pesanti, con segnale di annullamento propagato ai sottoprocessi. Accorpare richieste identiche già attive. Interrompere i figli e scartare risultati tardivi.
- `pipeline.py` coordina catalogo → media → speech → editorial oppure catalogo → media → thumbnails. Ricontrollare la versione dopo il lavoro. Nessuna scrittura nella raccolta durante la generazione.
- `cache.py` forma chiavi da contenuto, versione della fase, modello, lingua e parametri rilevanti. Per miniature includere riferimenti, prompt e titolo. Conservare artefatti completati con pubblicazione atomica. Eliminare WAV e immagini temporanee inutili. Consentire lo svuotamento della sola cache.

Un riavvio marca i lavori attivi come interrotti e riparte su richiesta dall'ultimo risultato valido. Non registrare prompt, trascrizioni o percorsi completi nei log. La cache locale può contenere testi personali, da indicare nelle impostazioni.

**Prova** Richiedere due volte lo stesso video, verificare una sola trascrizione, annullare a metà e simulare un riavvio. Non perdere mai una miniatura già esportata.

## Uso dalla versione 0.9

Costruire Jobs(Pipeline(settings, catalog, speech, model)) una sola volta per processo. submit(JobRequest) restituisce subito Job. status(id) legge SQLite, cancel(id) è idempotente. Chiudere con close() prima di rilasciare il client Ollama. Gli eventi di arresto interrompono FFmpeg e Whisper. Una richiesta HTTP già inviata a Ollama può terminare prima di liberare il worker. Il suo risultato tardivo viene ignorato.

refresh=True genera una variante separata senza sovrascrivere i risultati precedenti. Il riuso dopo un riavvio richiede una nuova selezione del video e un nuovo invio con l'ID del catalogo corrente. Le chiavi usano versione, contenuto, opzioni e modelli. Una modifica ai parametri invalida la corrispondenza. Le miniature vengono renderizzate anche a piena risoluzione in cache per evitare di conservare i fotogrammi in memoria. Usare preview(id) e save(id, asset_id, version, create_dirs=False) per consultare ed esportare.

La cache contiene riferimenti, testi, risultati JPEG e cronologia in chiaro. clear() elimina i dati applicativi di questa raccolta a coda ferma. Il database resta inizializzato. Nessun file YT viene rimosso. I riferimenti caricati restano nella cache fino alla pulizia. Gli ID del catalogo sono validi solo per la sessione corrente.

## Windows · W03 e W06

[Piano di integrazione](../../docs/README.md#integrazione-windows) · implementato su Windows 11 x64.

In W03 verificare che cache.py rifiuti le giunzioni verso cartelle esterne. In W06 controllare in store.py e queue.py la chiusura delle connessioni SQLite e dei file temporanei. Interrompere un lavoro, riavviare e verificare `INTERRUPTED`. Ripetere la richiesta a cache calda e controllare che il cambio del video invalidi il risultato.

**W03 · implementato.** La cache controlla la radice e le sottocartelle results, refs e speech anche dopo la creazione.

**W06 · implementato.** Verificati recupero dei lavori interrotti, riuso della cache e rilascio del database tra due avvii.
