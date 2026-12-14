# Collaudo YT Studio 0.14 · 14 dicembre 2026

## Collaudo Windows

[Piano Windows](README.md#integrazione-windows) · W08 completato su Windows 11 x64.

**14 dicembre 2026 · verifica preliminare.** Windows 11 x64, build 22631, progetto su NTFS. La [simulazione di pip](FATTIBILITA.md#dipendenze-per-windows) con Python 3.11.9 e destinazione 3.12 è riuscita. FFmpeg, ffprobe, whisper-cli e Ollama non risultano nel PATH della sessione. Nessuna installazione o prova dell'applicazione.

| Prova da registrare | Evidenza richiesta | Stato |
| --- | --- | --- |
| W01 | [Installazione locale](../scripts/README.md#w01) e primo esito di pytest | Completato |
| W02 | Lettura protetta | Completato |
| W03 | Conflitto JPEG | Completato |
| W04 | Codec e tempi dei media | Completato |
| W05 | Modelli e parlato sintetico italiano | Completato. Parlato naturale da verificare |
| W06 | Edge, API e riavvio | Completato su Windows 11 |
| W07 | Installazione offline e avvio da un percorso con spazi | Completato |
| W08 | [Suite e integrità dei video](#w08) | Windows completato. Altri sistemi da verificare |

**W01 · 14 dicembre 2026.** CPython 3.12.16 x64, pip 26.3.1, pytest 9.2.0 e Playwright 1.66.0. Installazione modificabile di ytstudio-local 0.14.0 riuscita. `pip check` non segnala dipendenze mancanti o incompatibili.

`python -m studio --version` e la raccolta dei test si fermano in `studio/library/paths.py` alla riga 13. Windows non espone `os.O_DIRECTORY`. Sono coinvolti API, CLI, prova integrata, lavori, catalogo, media, trascrizione e miniature. Riprendere in W02.

Con `--continue-on-collection-errors` risultano 44 test superati, 4 saltati (due Bash, browser e ZIP facoltativo), 8 errori di raccolta e un avviso di deprecazione del plugin AnyIO. Nessun archivio generato. Il blocco di importazione è stato risolto in W02.

**W02 · 14 dicembre 2026.** `python -m studio --version` restituisce 0.14.0. Raccolta completa ripristinata. Su core e lettura del catalogo 36 prove superate, una saltata per privilegi sui link simbolici. Verificati giunzioni NTFS, rinomina bloccata e impronta. Quattro prove di scrittura rinviate a W03.

**W03 · 14 dicembre 2026.** `pytest -q tests/test_library.py tests/test_jobs.py` con temporanei in `.cache` su NTFS ha superato 22 prove. Due prove saltate per privilegi sui link simbolici. Verificati conflitto tra maiuscole, accessi concorrenti, destinazione aperta, pulizia e giunzione nella cache.

**W04 · 14 dicembre 2026.** FFmpeg e ffprobe 9.1 su Windows. `pytest -q tests/test_media.py tests/test_speech.py tests/test_end_to_end.py` ha superato 26 prove su clip sintetiche, compresi ricerca verso la fine, rotazione, audio ritardato e rilascio del file. Due prove facoltative con modelli rinviate a W05.

**W05 · 14 dicembre 2026.** 52 prove superate su speech, llm, editorial e thumbnails con `YT_TEST_WORD=cartella`. Superata anche `test_local_pipeline` su 28,8 s di parlato sintetico italiano (Microsoft Elsa), Whisper Small 1.8.5 e Qwen3 4B Q4_K_M con Ollama 0.40.22 locale e `OLLAMA_NO_CLOUD=1`. Prima bozza in 86,02 s di cui 5,36 s per la trascrizione. Seconda richiesta in 0,48 s. Cinque titoli, riepilogo e nessun capitolo sotto i 30 s. Miniature in 2,08 s e 0,59 s. Hash del video invariato. Eseguibili e modelli di prova in `.cache`, esclusi da Git. Nessuna disconnessione fisica della rete.

**W06 · 14 dicembre 2026.** `python -m pytest -q -rs --tb=short` con Edge, FFmpeg e Whisper ha superato 130 prove. Sei saltate, di cui due Bash, due link simbolici senza privilegi, ZIP facoltativo e prova con Ollama già superata separatamente in W05. Il comando doctor con entrambi i modelli ha confermato tutte le funzioni. Verificati riavvio, chiusura SQLite e rilascio del file alla disconnessione. In Edge senza modelli verificati ricerca, testo con accenti su due righe, salvataggio e conferma della sostituzione a scala 125%. Appunti e Ctrl+C simulati. Restano le prove manuali e le regressioni sugli altri sistemi.

**W07 · 14 dicembre 2026.** PowerShell 5.1 su NTFS. Tre prove Windows superate in test_scripts.py, compresa doppia installazione con `-Dev`, `PIP_NO_INDEX=1` e wheel locali in una nuova copia con spazi e accenti. Due avvii da cartella esterna, API health raggiungibile senza modelli e arresto con Ctrl+Break. `models.ps1 all` ha verificato entrambe le impronte locali. Download iniziale e ripresa di rete via PowerShell ancora da collaudare.

### W08

**14 dicembre 2026 · Windows 11 x64, NTFS.** La suite con Edge, Whisper e installazione offline da wheel ha superato 133 prove in 77,74 s, senza errori. Sei prove saltate nel comando principale. Due richiedono POSIX, due la creazione di link simbolici vietata al profilo corrente, una l'esportazione ZIP facoltativa e una la pipeline con Ollama, superata separatamente su entrambi i campioni. Verificate le giunzioni NTFS e la sintassi dei quattro script Bash con Git per Windows.

Al primo tentativo WebKit ha interrotto connessioni video lasciando il server in attesa alla chiusura. Dopo la selezione di SelectorEventLoop su Windows sono passate le prove con WebKit e Chromium di Playwright e con Edge. Il server ha rilasciato la porta. Con `models.ps1 serve` e `start.ps1` la diagnostica ha confermato catalogo, miniature, salvataggio, trascrizione e testi.

| Campione | Trascrizione | Testi inclusa trascrizione | Testi da cache | Miniature | Miniature da cache |
| --- | --- | --- | --- | --- | --- |
| 5 minuti | 15,14 s | 88,41 s | 0,55 s | 1,95 s | 0,70 s |
| 30 minuti | 15,48 s | 88,06 s | 0,59 s | 1,91 s | 0,69 s |

I [filmati sintetici](../tests/README.md#campioni-sintetici-w08) contengono le stesse cinque frasi di Microsoft Elsa a distanza di 60 e 360 secondi. Le lunghe pause digitali sono escluse dal riconoscimento. I tempi non sono rappresentativi del parlato continuo. In entrambe le prove i cinque inizi coincidono con gli intervalli previsti. Alcune etichette derivate dalle pause sono lunghe e il riepilogo omette la parte finale sull'esportazione. Rivedere i testi prima della pubblicazione.

Whisper Small e Qwen3 4B sono stati eseguiti localmente, con cloud disabilitato. La cache applicativa ha occupato rispettivamente 2.322.935 e 2.256.754 byte. I picchi di memoria residente osservati sui singoli processi sono circa 0,75 GiB per whisper-cli e 2,50 GiB per llama-server. Sono misure parziali, escluse la memoria video e le altre componenti. SHA-256 invariati per video e copie. Riaperti i JPEG 3840 × 2160 e verificati conflitto e pulizia. Superate anche le prove senza audio e con silenzio.

| Sistema | Verifiche residue |
| --- | --- |
| Windows | Parlato naturale, tempo di correzione, appunti di sistema, download dei pesi da zero e ripresa interrotta. La rete non è stata discollegata fisicamente |
| macOS | Nessun dispositivo disponibile. Ripetere la suite e verificare Safari, font e volumi esterni |
| Linux | Nessuna distribuzione attiva nella sessione. Ripetere la suite sulle modifiche Windows |

## Collaudo precedente su Linux

Linux x86_64, Python 3.12.16, FFmpeg 7.1.6, whisper.cpp 1.8.5 con Small multilingue e Ollama 0.40.22 con Qwen3 4B Q4_K_M su CPU. I modelli erano presenti sul disco e l'inferenza era locale. I test operano su copie in cartelle temporanee. Nessun caricamento su YouTube.

I campioni da 5 e 30 minuti contengono le stesse cinque frasi sintetiche italiane, distribuite a intervalli di uno e sei minuti. I temi sono scelta delle registrazioni, volume, montaggio, copertina ed esportazione. La traccia video è un segnale di prova a 960 × 540. Le lunghe pause permettono di verificare la sincronizzazione. Il tempo di esecuzione non è una stima per 30 minuti di parlato continuo su Mac.

Il test integrato confronta gli hash SHA-256 prima e dopo, esegue le due generazioni con cache vuota e poi piena, verifica il testo da copiare, riapre il JPEG a 3840 × 2160 e controlla che una seconda scrittura richieda conferma. La pulizia della cache lascia intatti originale e copertina. Il campione senza voce è un filmato senza traccia audio. Il test esclude la generazione editoriale e consente le miniature. Una prova separata usa una traccia con silenzio.

## Problemi individuati

- Nella prima prova da cinque minuti il modello ha omesso i capitoli. Ora il programma integra tempi ricavati dalle pause lunghe quando identifica almeno tre sezioni e mostra un avviso. Il controllo automatico può verificare anche la distanza dai tempi attesi.
- Le pause di silenzio digitale sono escluse dal lavoro del riconoscitore conservando gli offset. L'annullamento è controllato anche durante il calcolo dell'impronta di file grandi.
- Alcune frasi del riepilogo erano unite senza punto. È stata aggiunta la punteggiatura mancante prima di comporre il testo.
- I testi vanno riletti. In una trascrizione «filmato» è diventato «firmato». Alcuni titoli descrivono una sola fase del video. La risoluzione di esportazione della miniatura non ricostruisce dettagli assenti nei fotogrammi.
- Una prima esecuzione da 30 minuti, con più prove concorrenti, ha ricevuto un errore 500 da Ollama. Il lavoro è stato segnato come fallito senza pubblicare una bozza parziale.

## Risultati sui due campioni

| Durata | Testi inclusa trascrizione | Testi da cache | Miniature | Miniature da cache | Scarto massimo sui 5 capitoli |
| --- | --- | --- | --- | --- | --- |
| 5 min | 83,16 s | 0,10 s | 3,27 s | 0,10 s | 1 s |
| 30 min | 147,14 s | 0,20 s | 3,31 s | 0,10 s | 1 s |

In entrambi i casi sono passate le quattro prove integrate. I tempi riguardano singole esecuzioni con carico variabile, anche concorrente. La cache applicativa inizialmente vuota ha occupato circa 2,2 MB per campione, esclusi i modelli. La trascrizione ha richiesto rispettivamente 34 e 44 secondi. Il rilevamento dei cinque inizi entro un secondo riguarda solo questi esempi con pause nette. Per un video reale verificare anche la pertinenza delle etichette.

## Verifiche sul dispositivo

Restano da misurare sul MacBook Air la memoria di picco, i tempi con parlato naturale continuo e i minuti necessari per correggere titoli, descrizione e capitoli. Provare Safari e la copia negli appunti di sistema. Per ripetere il collaudo con copie di video propri seguire [la guida ai test](../tests/README.md). Lo ZIP esclude modelli, ambiente Python, cache e video di prova.

## Prova storica della 0.14 sullo ZIP estratto

124 test superati in 171,68 secondi su Linux. Resta da ripetere la prova manuale completa in Chromium con i modelli reali dopo un errore di Ollama durante le prove concorrenti.
