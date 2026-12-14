# Fattibilità e decisioni da verificare

Stime progettuali su MacBook Air M2, 16 GB, per video orizzontali in italiano. Nessuna misura di velocità è stata eseguita.

| Funzione | Stima | Condizione principale |
| --- | --- | --- |
| Navigazione e salvataggio | 10/10 | Permessi macOS e cartella corretta |
| Titoli copiabili | 9/10 | Parlato informativo, revisione dell'autore |
| Descrizione e capitoli | 8/10 | Trascrizione comprensibile e cambi di argomento |
| Miniature con composizione | 8/10 | Fotogrammi nitidi e grafica leggibile |
| Scene create liberamente da prompt e riferimenti | 5/10 | Qualità e prestazioni locali da dimostrare |

## Cosa significa «generare»

La proposta gratuita di base usa immagini reali, tagli, palette, titoli e impaginazioni differenti. Un LLM può tradurre richieste come «sfondo scuro, titolo giallo a sinistra» in parametri controllati. I riferimenti possono ispirare colori e disposizione. Questo non crea oggetti o ambienti inesistenti. Se si richiede sintesi libera, prima di scrivere il modulo verificare un modello compatibile con Apple Silicon, licenza dei pesi, uso delle immagini di riferimento, memoria, durata e dettaglio effettivo. Non sostituirlo in silenzio con un collage o con un servizio a crediti.

Per video privi di parlato il modello testuale non sa che cosa accade sullo schermo. Chiedere note o trascrizione con tempi. Un'analisi visiva futura richiede una prova separata. Il testo automatico è una bozza da controllare.

## Fonti e conseguenze pratiche

- [YouTube, miniature](https://support.google.com/youtube/answer/72431?hl=en) consiglia 3840 × 2160 in 16:9 per i video standard, larghezza minima 640 px. Si sceglie JPEG sotto 50 MB su desktop. Una tela grande non ricrea dettagli mancanti e non garantisce clic. Gli Shorts verticali hanno requisiti diversi.
- [YouTube, capitoli](https://support.google.com/youtube/answer/9884579?hl=en) richiede il primo a 00:00, almeno tre tempi crescenti e capitoli di almeno 10 secondi. La disponibilità dipende anche dal canale.
- [FFmpeg](https://ffmpeg.org/ffmpeg.html) e [ffprobe](https://ffmpeg.org/ffprobe.html) per estrazione e ispezione. [Pillow](https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html) per testo e composizione.
- [whisper.cpp](https://github.com/ggml-org/whisper.cpp) per inferenza locale su Apple Silicon. Provare small multilingue e confrontare base multilingue se necessario.
- [Qwen3 4B](https://ollama.com/library/qwen3:4b) su [Ollama con output strutturato](https://docs.ollama.com/capabilities/structured-outputs) per produrre dati da validare. Lo schema non certifica la verità dei contenuti.

Ricontrollare le specifiche prima del rilascio. Annotare versioni e licenze dei componenti effettivamente installati. Nessun modello o font viene ridistribuito in questa consegna.

## Dipendenze per Windows

**Verifica del 14 dicembre 2026.** Confrontati `pyproject.toml`, `scripts/requirements.lock` e i metadati di [PyPI](https://pypi.org/). Per CPython 3.12 x64 sono disponibili tutte le 19 versioni fissate. La simulazione di pip ha risolto anche il gruppo di sviluppo.

| Componente | Esito e prova residua |
| --- | --- |
| FastAPI, Uvicorn, Pydantic, HTTPX, python-multipart, setuptools e 11 dipendenze indirette | 17 pacchetti indipendenti dalla piattaforma. Click 8.4.2 richiede anche colorama su Windows. pip ha scelto 0.4.6. Versione fissata in W01 con un marcatore Windows |
| [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/#files) e [pydantic-core 2.46.4](https://pypi.org/project/pydantic-core/2.46.4/#files) | Entrambe le distribuzioni binarie `cp312-cp312-win_amd64` sono disponibili |
| pytest e [Playwright](https://playwright.dev/python/docs/intro) | Risolte le versioni 9.2.0 e 1.66.0. Installare e provare i browser separatamente. Per i test desktop Playwright indica Windows 11 o successivo |
| [FFmpeg e ffprobe](https://ffmpeg.org/download.html) | Sono disponibili build Windows. Verificare entrambi gli eseguibili, i codec della raccolta e libx264 per la clip dei test |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | Supporta Windows. Provare whisper-cli con il modello small multilingue e il formato JSON atteso |
| [Ollama](https://docs.ollama.com/windows) | Disponibile da Windows 10 22H2. Verificare qwen3:4b sul PC di prova e misurare memoria e tempi |

Sul PC esaminato `python` avvia la 3.11.9. Per W01 è stata installata [una copia locale della 3.12.16](../scripts/README.md#w01). Il progetto richiede almeno la 3.12. La verifica seguente simula la destinazione e non esegue il codice con Python 3.12.

```powershell
python -m pip install --dry-run --no-cache-dir --disable-pip-version-check --ignore-installed --only-binary=:all: --platform win_amd64 --python-version 3.12 -r scripts/requirements.lock "pytest>=8,<10" "playwright>=1.50,<2"
```

**Blocchi della versione 0.14.** In `library/paths.py` le costanti POSIX sono valutate già all'importazione. Catalogo e scrittura usano operazioni relative a descrittori di directory. In `media/runner.py` il processo figlio riceve il descrittore tramite `pass_fds` e `/dev/fd`. Vedi [operazioni sui file](https://docs.python.org/3.12/library/os.html), [processi figli](https://docs.python.org/3.12/library/subprocess.html#subprocess.Popen) e [piano W02–W04](README.md#integrazione-windows).
