# Test incrementali e unità 13

Unità 01 e 02 completate con 23 casi in test_core.py e 16 in test_library.py. Aggiungere un test insieme a ciascuna unità. Usare pytest, tmp_path e servizi simulati per la suite ordinaria. In conftest.py costruire una raccolta YT temporanea con tutte le voci previste. Non accedere mai alla raccolta personale dai test.

| File previsto | Casi minimi |
| --- | --- |
| test_core.py | Configurazione, JSON, vincoli e percorsi |
| test_library.py | File mancanti, nomi Unicode, link esterni, salvataggi concorrenti |
| test_media.py | Colori e toni generati localmente, rotazione e offset audio |
| test_speech.py | Segmenti sintetici, silenzio, lingua e tempi |
| test_llm.py | JSON non valido, timeout, servizio assente |
| test_editorial.py | Capitoli, duplicati e contenuti senza riscontro |
| test_thumbnails.py | Proporzioni, dimensioni, leggibilità, riferimenti corrotti |
| test_jobs.py | Annullamento, riavvio, cache e modifica del video |
| test_api.py | Streaming, errori, origine, associazione candidato/video |
| test_cli.py | Diagnostica, avvio e arresto |
| test_browser.py | Playwright con media sintetici, copia, modifica e conflitto |
| test_end_to_end.py | Percorso integrato con modelli locali esplicitamente abilitati |

## Collaudo sul Mac

Registrare separatamente test simulati, prove con strumenti reali e verifiche umane. Usare campioni autorizzati di 5 e 30 minuti con parlato italiano e uno senza voce. Ripetere a cache vuota e calda. Annotare modello, versione, durata per fase, picco memoria, spazio su disco, reattività del browser e tempo di correzione manuale. Concordare la soglia di attesa accettabile prima di dichiarare le prestazioni adeguate.

Controllare che ogni titolo sia sostenuto dal contenuto. Confrontare gli inizi dei capitoli con annotazioni umane. Verificare che nessuna sezione sia sotto dieci secondi e che il testo incollato mantenga le righe. Aprire il JPEG esportato e controllare il percorso, la nitidezza e la leggibilità su schermo piccolo. Confrontare gli hash dei media originali prima e dopo. Ripetere offline con i modelli già presenti.

Esito da annotare per ogni prova in STATO.md con data, ambiente, risultato atteso, osservato e motivo delle prove saltate. Se le soluzioni gratuite falliscono, descrivere il limite prima di proporre altre tecnologie.

Unità 03 completata con otto prove in test_media.py. Installare FFmpeg 7 o successivo con ffprobe per eseguirle tutte.

Unità 04 completata con 15 prove in test_speech.py, di cui una opzionale con modello reale. Per attivarla usare un video breve con voce italiana autorizzato, whisper-cli nel PATH e i pesi locali:

```bash
YT_TEST_VIDEO="/percorso/video.mp4" YT_TEST_MODEL="$HOME/.local/share/YTStudio/models/ggml-small.bin" YT_TEST_WORD="cartella" python -m pytest -q
```

Sostituire cartella con una parola effettivamente pronunciata. Senza YT_TEST_VIDEO il test reale viene saltato. Nessun peso o video è incluso.

Unità 05 · test_llm.py usa httpx.MockTransport per errori, schema e riferimenti. Per controllare la qualità su un video reale, confrontare titoli e descrizione con il parlato e ascoltare i cambi di argomento agli orari dei capitoli. In test_browser.py, test_prompt_progress simula un lavoro al 42% e verifica ritratto, copia del testo e download. In test_jobs.py, test_document crea il PDF con e senza immagini e verifica la pulizia della cache.

Unità 06 · test_editorial.py usa un modello simulato per 10 casi di durata, copia, modifica e sintesi.

Unità 07 · test_thumbnails.py contiene dieci prove con immagini in memoria, riferimento facoltativo, regole offline, file danneggiati, sfondi scuri e pubblicazione JPEG tramite il catalogo.

Unità 08 · test_jobs.py verifica cache, riavvio, annullamento e salvataggio con video temporanei e servizi simulati.

Unità 09 · test_api.py usa httpx.ASGITransport sulla stessa origine del server senza richiedere porte aperte.

Unità 10 · test_cli.py verifica doctor, radice assente, porta già occupata e avvio TCP con streaming e SIGINT. Arrestare eventuali istanze prima di eseguire le prove per evitare di saltare il test della porta.

Unità 11 · test_browser.py avvia un server temporaneo e usa una clip H.264 generata da FFmpeg con libx264. Installare il gruppo dev e i browser con python -m playwright install chromium webkit. Eseguire separatamente YT_BROWSER=chromium python -m pytest -q tests/test_browser.py e YT_BROWSER=webkit python -m pytest -q tests/test_browser.py. YT_BROWSER_BIN permette di scegliere un eseguibile compatibile. Le prove non usano la raccolta personale.

Unità 12 · test_scripts.py controlla sintassi Bash, scelta esplicita dei modelli e, solo su richiesta, contenuto dello ZIP temporaneo (`YT_TEST_PACKAGE=1`). Per il collaudo sul Mac seguire anche scripts/README.md.

## Unità 13 · collaudo ripetibile

La suite standard comprende anche un video senza traccia audio, l'interruzione durante la lettura del file e gli offset in presenza di lunghe pause. Per i modelli reali, installare prima le dipendenze di sviluppo e i modelli come nel README. Chiudere YT Studio per liberare la porta della prova browser. Lasciare in esecuzione una sola istanza di Ollama.

```bash
source .venv/bin/activate
export YT_TEST_MODEL="$HOME/.local/share/YTStudio/models/ggml-small.bin"
export YT_E2E_VIDEO="/percorso/filmato-italiano.mp4"
python -m pytest -s -q tests/test_end_to_end.py
```

Per ogni durata usare un video autorizzato diverso, con parlato e fotogrammi nitidi. La prova lavora su una copia temporanea, calcola l'impronta prima e dopo e salva la miniatura in una raccolta temporanea. Le proposte e i tempi vengono stampati nel terminale. Le chiamate di inferenza usano i modelli locali installati. La seconda richiesta verifica il riuso della cache. Se si conoscono in anticipo gli inizi in secondi, impostare per esempio YT_E2E_STARTS=0,60,120,180,240. La tolleranza è di due secondi. Omettere questa variabile per filmati di cui non si conoscono i tempi. Annotare sul Mac la memoria in Monitoraggio Attività, la durata della correzione manuale e l'usabilità durante l'elaborazione. Vedi [rapporto](../docs/COLLAUDO.md).

## Windows · W01–W08

[Piano di integrazione](../docs/README.md#integrazione-windows) · [esiti W01–W08](../docs/COLLAUDO.md#collaudo-windows).

Da W01 test_scripts.py esegue le prove Bash solo su sistemi POSIX con Bash. La prova dello ZIP richiede una scelta esplicita. Per ogni passo eseguire i test del modulo e annotare i casi saltati. In test_library.py distinguere permessi per i link simbolici e prove con giunzioni NTFS. In test_cli.py controllare la chiusura del server anche su Windows.

Per ripetere W08 eseguire setup.ps1 con `-Dev`. Usare un terminale PowerShell nella cartella del progetto. Per i test che chiamano direttamente Python occorre rendere visibili ffmpeg, ffprobe e whisper-cli nel PATH della sessione. Nella copia di prova il primo comando carica le funzioni di windows.ps1. Con la policy Restricted aprire prima una sessione dedicata con `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned`.

```powershell
. .\scripts\windows.ps1
$env:PATH = Get-StudioPath
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $PWD ".cache\browsers"
$python = ".\.venv\Scripts\python.exe"
& $python -m pytest -q -rs
& $python -m playwright install chromium webkit
$env:YT_BROWSER = "chromium"
& $python -m pytest -q tests/test_browser.py
$env:YT_BROWSER = "webkit"
& $python -m pytest -q tests/test_browser.py
Remove-Item Env:YT_BROWSER
```

Per le prove reali impostare con `$env:` le variabili delle prove Whisper e di fine percorso descritte sopra. Ripetere su campioni autorizzati da 5 e 30 minuti e senza voce. Registrare a parte le verifiche manuali su Edge e le regressioni su Linux e macOS.

**W06 · implementato.** conftest.py avvia un server locale e simula Ctrl+C nel figlio su Windows. Per Edge usare `YT_BROWSER=chromium` e `YT_BROWSER_BIN` con il percorso di msedge.exe. Il test intercetta la scrittura degli appunti senza modificare quelli di sistema.

**W07 · implementato.** Per ripetere la doppia installazione imposta `YT_TEST_WHEELS` con il percorso di una cartella di wheel per il lock e il gruppo dev. Il test usa una copia temporanea e disabilita gli indici pip.

### Campioni sintetici W08

Con FFmpeg nel PATH, una voce italiana di Windows e Ollama locale già avviato, scegli una destinazione nuova. Indica in `YT_TEST_MODEL` il file Whisper Small presente sul PC. Il generatore usa cinque frasi identiche con intervalli diversi nei due video. Non legge la raccolta personale.

```powershell
$campioni = Join-Path $PWD (".cache\W08-" + [guid]::NewGuid())
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\tests\windows_samples.ps1 $campioni
$env:YT_TEST_MODEL = (Resolve-Path .cache\ggml-small.bin).Path
foreach ($minuti in 5,30) {
    $env:YT_E2E_VIDEO = Join-Path $campioni "Prova $minuti minuti.mp4"
    $env:YT_E2E_STARTS = (0..4 | ForEach-Object { $_ * 12 * $minuti }) -join ','
    & $python -m pytest -q -s tests/test_end_to_end.py -k local_pipeline
}
Remove-Item Env:YT_E2E_VIDEO, Env:YT_E2E_STARTS
```

Per confrontare le prestazioni, eseguire un filmato alla volta, scaricare Qwen3 dalla memoria fra i due avvii e tenere separate le prove dei browser. Il collaudo sintetico misura il riconoscimento su frasi distanziate. Restano da valutare il parlato continuo e la revisione editoriale.
