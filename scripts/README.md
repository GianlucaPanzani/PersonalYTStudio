# Unità 12 · installazione e consegna

- `check_macos.sh` controlla architettura, versioni, spazio, Python, FFmpeg, ffprobe, whisper-cli e Ollama. Mostrare istruzioni per componenti mancanti senza cambiare il sistema.
- `setup.sh` crea .venv e installa le dipendenze Python fissate dopo il collaudo. Specificare i prerequisiti esterni e i comandi macOS verificati nel README.
- `models.sh` scarica su richiesta i pesi Whisper multilingue e il modello Ollama scelto. Indicare origine, dimensioni, identificativi e checksum verificabili. Riutilizzare file integri e gestire download interrotti.
- `start.sh` inoltra il percorso YT con virgolette al comando serve. Non aprire porte pubbliche.
- `package.py` crea solo su richiesta uno ZIP da un elenco esplicito di sorgenti, guide, test e configurazione. Escludere media, modelli, log, database, cache e credenziali.

**Prova** Installazione in cartella con spazi, seconda esecuzione senza duplicazioni, avvio offline dopo i download. Registrare nel README la procedura realmente testata e i limiti riscontrati.

## Versione 0.13

I comandi di prima installazione sono nel [README generale](../README.md). Gli script sono compatibili con Bash 3.2 e successivi. Usare bash anche se il terminale del Mac usa zsh. check_macos.sh non installa software. Le formule Homebrew sono [Python](https://formulae.brew.sh/formula/python@3.12), [FFmpeg](https://formulae.brew.sh/formula/ffmpeg), [whisper.cpp](https://formulae.brew.sh/formula/whisper.cpp) e [Ollama](https://formulae.brew.sh/formula/ollama).

setup.sh crea .venv e riutilizza l'ambiente Python 3.12 nella cartella del progetto. requirements.lock fissa le 19 dipendenze comuni e, da W01, colorama per Windows. Il gruppo di sviluppo con pytest e Playwright è facoltativo. Evita di spostare .venv su un altro computer. Esegui lo script nel nuovo percorso.

### Modelli

- `bash scripts/models.sh whisper` scarica [ggml-small.bin](https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin), 466 MiB, in ~/.local/share/YTStudio/models. SHA-256 atteso 1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b. Usa un file .part e pubblica il risultato solo dopo verifica. In caso di interruzione ripeti il comando. Un modello esistente diverso è lasciato intatto.
- `bash scripts/models.sh ollama` richiede il server Ollama su 127.0.0.1:11434 e controlla il manifest locale di [qwen3:4b](https://ollama.com/library/qwen3:4b), circa 2,5 GB. Digest atteso 359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7. Il client Ollama gestisce trasferimenti e verifica dei livelli. Se il tag punta a una revisione differente, lo script lo segnala e termina. Controlla la revisione prima di adottarla. Il controllo riguarda l'installazione e non blocca un modello già presente quando usi start.sh.
- `bash scripts/models.sh all` esegue entrambe le operazioni. Dopo il primo download i file verificati vengono riusati. Le elaborazioni non richiedono internet. Il server Ollama resta indipendente da YT Studio.

### Avvio e distribuzione

start.sh accetta la radice della raccolta, anche relativa, e le opzioni --cache-base e --whisper-model. Conserva i percorsi tra virgolette. Il server resta accessibile su 127.0.0.1:8765. Se la porta risulta occupata, arresta l'istanza precedente. I dettagli dei limiti dei filesystem sono nella guida di studio/library.

Solo se richiesto, `python3.12 scripts/package.py` ricrea la versione corrente in dist. Per cambiare cartella usa --out. Prima di esportare verifica l’elenco FILES. Il programma rifiuta file mancanti e link simbolici e verifica lo ZIP prima di sostituire l'archivio della stessa versione. Non include modelli, ambiente Python, cache o media personali.

## Windows · W01 e W07

[Piano di integrazione](../docs/README.md#integrazione-windows) · W01 completato, W07 da eseguire.

### W01

Sul PC di prova l'ambiente è già pronto. Dalla radice del progetto usare PowerShell senza attivazione. Conservare `.cache\python` perché contiene l'interprete di base della `.venv`. Entrambe le cartelle sono escluse da Git.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip check
& $py -m studio --version
& $py -m pytest -q -rs --tb=line
& $py -m pytest -q -rs --tb=short --continue-on-collection-errors
```

Per il blocco della CLI e della raccolta dei test vedere il [rapporto W01](../docs/COLLAUDO.md#collaudo-windows). L'ultimo comando esegue anche le prove indipendenti dal catalogo.

**Prima installazione in una nuova copia.** Se disponi già di CPython 3.12 x64 usa il suo eseguibile per creare `.venv`. Sul PC con Python 3.11 e pip è stata usata questa procedura locale, senza modificare il registro o il PATH.

```powershell
python -m pip install --no-user --only-binary=:all: --no-deps --target .cache\uv-tool uv==0.13.15
.\.cache\uv-tool\bin\uv.exe python install 3.12.16 --install-dir .cache\python --no-bin --no-cache --no-config --no-registry
.\.cache\python\cpython-3.12.16-windows-x86_64-none\python.exe -m venv .venv
```

Dopo aver creato l'ambiente installa le dipendenze e il progetto in modalità modificabile.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --no-user --only-binary=:all: -r scripts/requirements.lock "pytest>=8,<10" "playwright>=1.50,<2"
& $py -m pip install --no-index --no-user --no-build-isolation -e '.[dev]'
& $py -m pip check
```

### W07

1. Affiancare `check_windows.ps1`, `setup.ps1`, `models.ps1` e `start.ps1` agli script Bash. Risolvere il progetto da `$PSScriptRoot`, conservare gli argomenti con spazi e propagare i codici di uscita. Separare diagnosi e download. Richiedere la scelta esplicita dei modelli e verificare le stesse impronte di models.sh.
2. Aggiornare test_scripts.py. Provare il progetto con PowerShell, una seconda installazione e un avvio senza modelli. Conservare le prove Bash sui sistemi che le eseguono.
