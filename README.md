# YT Studio · preparazione di video per YouTube

**Versione 0.14 · fase 13.** [Installazione e avvio](scripts/README.md) · [Collaudo e limiti](docs/COLLAUDO.md) · [Stato del progetto](STATO.md).

YT Studio prepara un PDF da allegare a una chat. La trascrizione e la creazione del documento avvengono sul computer. Il servizio esterno riceve il contenuto solo quando decidi di condividerlo.

## Preparare il prompt

1. Seleziona un video con parlato. Lascia attiva la casella per includere cinque fotogrammi casuali, uno per quinto del video.
2. Aggiungi, se vuoi, fino a cinque immagini JPG o PNG. Seleziona «Persona da mostrare» per i ritratti. Scrivi eventuali vincoli nelle istruzioni aggiuntive.
3. Premi «Genera prompt». Whisper riusa la trascrizione in cache quando disponibile. La percentuale si riferisce all’audio elaborato.
4. Scarica il PDF e controllalo prima di allegarlo alla chat. «Copia testo» trasferisce solo il testo. La lettura delle immagini nel PDF e la creazione di file scaricabili dipendono dal modello scelto.

Il [template interno](studio/editorial/prompt.md) richiede cinque titoli, tre descrizioni con capitoli e quattro miniature. Il flusso non richiede Ollama o Qwen. Le funzioni precedenti restano disponibili nel backend.

## Cartelle della raccolta

Scegli come radice la cartella che contiene `Videos`, `Music`, `Images` e `Links`. Le registrazioni si trovano in `Videos/Screen` e `Videos/Face`. «Video pubblicati» apre `Videos/Uploaded`. Le copertine esistenti si trovano in `Images/Miniatures`. Sui dischi che distinguono maiuscole e minuscole rispetta questi nomi.

Per aggiungere un sito, salva un collegamento Internet Windows (`.url`) o macOS (`.webloc`) in `Links`. Aggiorna il catalogo e scegli «Collegamenti». Controlla il dominio sotto il nome e fai clic per aprire il sito in una nuova scheda. Vedi la [guida della raccolta](studio/library/README.md).

## Primo avvio su Windows

Verificato su Windows 11 x64 e disco locale NTFS con Edge, Chromium e WebKit. Da PowerShell entra nella cartella del progetto. Su questo PC l'ambiente è già pronto. Per una copia nuova servono Python 3.12 x64 e, per i video, FFmpeg e ffprobe. Vedi [componenti e modelli](scripts/README.md#w07). I comandi usano RemoteSigned per la singola esecuzione.

1. Controlla gli strumenti. Esegui setup alla prima installazione o dopo un aggiornamento delle dipendenze.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\scripts\check_windows.ps1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\scripts\setup.ps1
```

2. Installa whisper-cli se manca e prepara i pesi di Whisper una sola volta.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\scripts\models.ps1 whisper
```

3. Sostituisci `E:\Video\YT` con la tua raccolta. Per gli avvii successivi basta l'ultimo comando con il percorso corretto.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\scripts\start.ps1 "E:\Video\YT" -Doctor
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\scripts\start.ps1 "E:\Video\YT"
```

Apri [YT Studio](http://127.0.0.1:8765) in Edge. Per fermare il servizio premi Ctrl+C nel terminale. Scarica il PDF prima di chiudere la pagina. Vedi [collaudo Windows](docs/COLLAUDO.md#collaudo-windows) e [piano in otto passi](docs/README.md#integrazione-windows).

## Primo avvio sul Mac

Tieni la cartella del progetto separata dai video. Nel Terminale entra in YTStudio, la cartella contenente questo README. Sostituisci "$HOME/Movies/YT" con la cartella YT esistente. Mantieni le virgolette se ci sono spazi.

1. Controlla cosa è disponibile.

```bash
bash scripts/check_macos.sh
```

2. Se usi [Homebrew](https://brew.sh/), installa solo i componenti mancanti. Python 3.12 basta per aprire il sito. Per il PDF servono FFmpeg, ffprobe e Whisper.

```bash
brew install python@3.12 ffmpeg whisper.cpp
bash scripts/setup.sh
```

3. Prepara i pesi multilingue una sola volta.

```bash
bash scripts/models.sh whisper
```

4. Avvia il sito. Ripeti questo comando per gli avvii successivi.

```bash
bash scripts/start.sh "$HOME/Movies/YT"
```

Apri [YT Studio sul tuo Mac](http://127.0.0.1:8765). Scegli un video dalla libreria e premi «Genera prompt». Per fermare il server premi Ctrl+C nel terminale di avvio. Scarica prima il PDF. Vedi la [guida grafica](web/README.md) e le [istruzioni di installazione](scripts/README.md).

## Verifica e sviluppo

Per la diagnostica senza avvio esegui `.venv/bin/python -m studio doctor --root "$HOME/Movies/YT"`. Per i test usa `.venv/bin/python -m pip install -e '.[dev]'` e `.venv/bin/python -m pytest -q`. Le prove facoltative dei browser e di Whisper sono descritte nella [guida dei test](tests/README.md). Il file pyproject.toml configura pacchetti e risorse web. .gitignore esclude gli artefatti locali. Gli script di installazione sono stati eseguiti su Linux con Python 3.12 e verificati per la disponibilità delle dipendenze su Apple Silicon. Resta la prova nativa sul Mac.

## Dove trovare le specifiche

Ogni cartella contiene una guida. I nomi dei file sorgente nelle guide sono il piano di sviluppo. Quando un file viene creato, aggiornarne descrizione e stato.

| Guida | Responsabilità |
| --- | --- |
| [STATO.md](STATO.md) | Prossima consegna e istruzioni di ripresa |
| [docs](docs/README.md) | Architettura, contratti, fattibilità e fonti |
| [studio](studio/README.md) | Avvio e collegamento dei moduli Python |
| [core](studio/core/README.md) | Configurazione, tipi ed errori |
| [library](studio/library/README.md) | Raccolta YT e salvataggio |
| [media](studio/media/README.md) | Analisi, audio e fotogrammi |
| [speech](studio/speech/README.md) | Trascrizione con tempi |
| [llm](studio/llm/README.md) | Modello linguistico locale |
| [editorial](studio/editorial/README.md) | Titoli, descrizione e capitoli |
| [thumbnails](studio/thumbnails/README.md) | Varianti grafiche, controlli ed esportazione |
| [jobs](studio/jobs/README.md) | Coda, cache e recupero |
| [api](studio/api/README.md) | Comunicazione tra browser e Python |
| [web](web/README.md) | Interfaccia e stati utente |
| [tests](tests/README.md) | Verifiche automatiche e sul Mac |
| [scripts](scripts/README.md) | Installazione, diagnostica e distribuzione |

## Scelte di base

Python e FastAPI con HTML, CSS e JavaScript nativi. Il backend legge direttamente dal disco e supporta la ricerca nel video. Nessun caricamento del video verso un servizio esterno. Il browser gestisce anteprime, moduli e appunti. SQLite conserva i lavori locali. Nessun account, server remoto, chiave a pagamento o abbonamento previsto. Restano i costi di hardware, corrente e download. Vedi [limiti e fonti](docs/FATTIBILITA.md).

Le funzioni di backend disponibili fino alla fase 07 sono descritte nelle guide di [media](studio/media/README.md), [trascrizione](studio/speech/README.md), [Ollama](studio/llm/README.md), [testi](studio/editorial/README.md) e [miniature](studio/thumbnails/README.md). Per le prove integrate usare il catalogo della stessa sessione. Le miniature si possono creare anche senza Ollama.
