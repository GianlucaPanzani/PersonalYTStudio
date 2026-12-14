# Unità 12 · installazione e consegna

- `check_macos.sh` controlla architettura, versioni, spazio, Python, FFmpeg, ffprobe, whisper-cli e Ollama. Mostrare istruzioni per componenti mancanti senza cambiare il sistema.
- `setup.sh` crea .venv e installa le dipendenze Python fissate dopo il collaudo. Specificare i prerequisiti esterni e i comandi macOS verificati nel README.
- `models.sh` scarica su richiesta i pesi Whisper multilingue e il modello Ollama scelto. Indicare origine, dimensioni, identificativi e checksum verificabili. Riutilizzare file integri e gestire download interrotti.
- `start.sh` inoltra il percorso YT con virgolette al comando serve. Non aprire porte pubbliche.
- `package.py` crea uno ZIP cumulativo da un elenco esplicito di sorgenti, guide, test e configurazione. Escludere media, modelli, log, database, cache e credenziali.

**Prova** Installazione in cartella con spazi, seconda esecuzione senza duplicazioni, avvio offline dopo i download, estrazione dello ZIP in un percorso nuovo. Registrare nel README la procedura realmente testata e i limiti riscontrati.

## Versione 0.13

I comandi di prima installazione sono nel [README generale](../README.md). Gli script sono compatibili con Bash 3.2 e successivi. Usare bash anche se il terminale del Mac usa zsh. check_macos.sh non installa software. Le formule Homebrew sono [Python](https://formulae.brew.sh/formula/python@3.12), [FFmpeg](https://formulae.brew.sh/formula/ffmpeg), [whisper.cpp](https://formulae.brew.sh/formula/whisper.cpp) e [Ollama](https://formulae.brew.sh/formula/ollama).

setup.sh crea .venv e riutilizza l'ambiente Python 3.12 nella cartella del progetto. requirements.lock fissa le 19 dipendenze di esecuzione e installazione. Il gruppo di sviluppo con pytest e Playwright è facoltativo. Con un archivio già estratto, evita di spostare .venv su un altro computer. Esegui lo script nel nuovo percorso.

### Modelli

- `bash scripts/models.sh whisper` scarica [ggml-small.bin](https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin), 466 MiB, in ~/.local/share/YTStudio/models. SHA-256 atteso 1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b. Usa un file .part e pubblica il risultato solo dopo verifica. In caso di interruzione ripeti il comando. Un modello esistente diverso è lasciato intatto.
- `bash scripts/models.sh ollama` richiede il server Ollama su 127.0.0.1:11434 e controlla il manifest locale di [qwen3:4b](https://ollama.com/library/qwen3:4b), circa 2,5 GB. Digest atteso 359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7. Il client Ollama gestisce trasferimenti e verifica dei livelli. Se il tag punta a una revisione differente, lo script lo segnala e termina. Controlla la revisione prima di adottarla. Il controllo riguarda l'installazione e non blocca un modello già presente quando usi start.sh.
- `bash scripts/models.sh all` esegue entrambe le operazioni. Dopo il primo download i file verificati vengono riusati. Le elaborazioni non richiedono internet. Il server Ollama resta indipendente da YT Studio.

### Avvio e distribuzione

start.sh accetta la radice della raccolta, anche relativa, e le opzioni --cache-base e --whisper-model. Conserva i percorsi tra virgolette. Il server resta accessibile su 127.0.0.1:8765. Se la porta risulta occupata, arresta l'istanza precedente. I dettagli dei limiti dei filesystem sono nella guida di studio/library.

`python3.12 scripts/package.py` ricrea la versione corrente in dist. Per cambiare cartella usa --out. Aggiorna FILES quando aggiungi file al progetto. Il programma rifiuta file mancanti e link simbolici e verifica lo ZIP prima di sostituire l'archivio della stessa versione. Non include modelli, ambiente Python, cache o media personali.
