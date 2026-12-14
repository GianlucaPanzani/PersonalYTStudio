# Unità 10 · avvio del servizio

File disponibili dalla versione 0.11.

- `__init__.py` espone la versione, senza inizializzare modelli.
- `__main__.py` gestisce con argparse i comandi doctor e serve descritti nel README. Una radice inesistente deve produrre un errore chiaro senza crearla.
- `bootstrap.py` costruisce configurazione, catalogo, adattatori, coordinatore e applicazione FastAPI in quest'ordine. Registra chiusura della coda e pulizia dei temporanei.
- `diagnostics.py` verifica permessi, cartelle mancanti, eseguibili, modello Whisper e risposta locale di Ollama. Restituisce stato per funzione e indicazioni per correggere problemi.

Usare Uvicorn su 127.0.0.1:8765 con un processo, senza reload. Se manca Ollama, rendere disponibili catalogo e anteprime. Le risorse web sono incluse nel pacchetto e la diagnostica è disponibile in alto a destra.

**Prova** Avviare con una cartella temporanea, leggere lo stato e interrompere. Nessun processo figlio deve restare attivo. Verificare anche la porta già occupata.

## Diagnostica e avvio

Eseguire i comandi dalla [guida principale](../README.md). Le opzioni --cache-base e --whisper-model sono disponibili per entrambi i comandi. La prima richiede una cartella separata dalla raccolta. La seconda indica il file .bin di Whisper multilingue. doctor stampa JSON e termina senza avviare processi o installare software. Il codice di uscita 0 indica che il controllo è terminato. Verificare anche features e suggestions. Una cartella non valida o una porta occupata causano uscita 2.

serve riserva la porta prima di aprire SQLite. Avvia un solo server su 127.0.0.1. La pagina iniziale mostra la postazione di lavoro. La diagnostica è disponibile in alto a destra. Per il token di sessione usare GET /api/v1/health come descritto nella [guida HTTP](api/README.md). Alla chiusura Ctrl+C annulla la coda, attende il worker e chiude le connessioni. Ollama è gestito separatamente.

La diagnostica conferma la presenza degli eseguibili e dei pesi e la risposta di Ollama, senza inferenza. Il controllo save verifica i permessi di base. La compatibilità con gli hard link dipende dal volume. Per le funzioni mancanti consultare le guide dei relativi moduli.

## Windows · W02 e W06

[Piano di integrazione](../docs/README.md#integrazione-windows) · implementato su Windows 11 x64.

In W02 verificare `python -m studio --version` dopo aver isolato gli import POSIX. In W06 eseguire `doctor` e `serve` sulla stessa raccolta temporanea con spazi nel nome. Controllare in diagnostics.py la ricerca degli eseguibili e le indicazioni sui componenti mancanti. Verificare ascolto locale, arresto con Ctrl+C e riuso della porta 8765.

**W06 · implementato.** La porta 8765 è riservata in esclusiva su Windows. La prova CLI avvia e arresta due volte il servizio e controlla che il database sia rinominabile.

**W08 · arresto del server.** Su Windows asyncio usa SelectorEventLoop per gestire le connessioni HTTP interrotte da WebKit. Il percorso di avvio POSIX resta affidato a Uvicorn. Verificati chiusura e riavvio sulla porta 8765.
