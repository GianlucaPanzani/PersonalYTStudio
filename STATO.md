# Ripresa del progetto

**Versione 0.14 · 13 unità implementate.** Risultati e verifiche residue in [COLLAUDO.md](docs/COLLAUDO.md). Lavorare direttamente sui file del progetto nel branch corrente.

## Prompt per la chat

**15 dicembre 2026 · branch `trascription`.** T01–T03 introducono il template interno, il PDF con allegati e il pannello unico. Aggiornare le dipendenze con setup sulle altre installazioni per includere ReportLab. Le API precedenti rimangono disponibili. Vedi [uso del prompt](README.md#preparare-il-prompt).

## Trascrizione e testi

**15 dicembre 2026 · branch `trascription`.** Aggiunti avanzamento di Whisper, riassunto strutturato in cache e generazione separata di titoli, descrizione e capitoli. Verificati il progresso su un breve campione e la modifica selettiva in Edge con risposte simulate. Resta da valutare la qualità dei testi di Qwen3 su un video reale.

## Windows

**14 dicembre 2026 · branch `win-integr-branch` · W08 completato su Windows.** Verificati [pacchetti e strumenti](docs/FATTIBILITA.md#dipendenze-per-windows). Versione invariata. Le unità 01–13 descrivono il lavoro già svolto.

**Verifiche residue.** Ripetere la suite su macOS e Linux, provare link simbolici con i privilegi necessari e misurare il parlato naturale. Per avviare questa copia seguire il [README](README.md#primo-avvio-su-windows). Tempi e limiti nel [collaudo W08](docs/COLLAUDO.md#w08).

| Passo | Oggetto | Stato |
| --- | --- | --- |
| W01 | Ambiente e dipendenze | Completato su Windows 11 x64 |
| W02 | Percorsi e lettura protetta | Completato su Windows 11 x64 |
| W03 | Salvataggio JPEG | Completato su Windows 11 x64 |
| W04 | Video e audio | Completato su Windows 11 x64 |
| W05 | Modelli e grafica | Completato su Windows 11 x64 |
| W06 | Servizio e browser | Completato su Windows 11 x64 |
| W07 | Installazione e avvio PowerShell | Completato su Windows 11 x64 |
| W08 | Collaudo nativo e regressioni | Windows completato. macOS e Linux da ripetere |

Per ogni consegna Windows completare un solo passo con le relative prove. Aggiornare la riga, le guide interessate e il [registro di collaudo](docs/COLLAUDO.md#collaudo-windows). Segnalare gli eventuali blocchi prima di modificare altri file o iniziare il passo successivo.

## Procedura per ogni consegna

Verificare il branch e leggere questo file, il README principale, [contratti](docs/CONTRATTI.md) e guida della singola unità. Implementare tutti i file previsti per quella cartella e i test relativi. Si possono aggiornare i collegamenti minimi nelle parti già completate. Non importare moduli futuri. Se una fase richiede più lavoro, fermarsi a una funzione verificabile e registrare il punto esatto. Non stimare la quota di 5 ore dai token del messaggio.

Aggiornare questa tabella e il README con file, comandi effettivi, test eseguiti, prove mancanti e prossima azione. Tenere separati stato del codice e verifica sul dispositivo. Creare uno ZIP solo su richiesta esplicita, fuori dal normale flusso di sviluppo.

| Unità | Cartella | Prerequisiti | Risultato verificabile | Stato |
| --- | --- | --- | --- | --- |
| 01 | studio/core | — | Configurazione, modelli, errori, pyproject.toml e primo test | Completata |
| 02 | studio/library | 01 | Inventario temporaneo e scrittura protetta | Completata |
| 03 | studio/media | 02 | Lettura di un filmato sintetico e tempi corretti | Completata |
| 04 | studio/speech | 03 | Segmenti con tempi, prova su parlato italiano | Completata |
| 05 | studio/llm | 01 | Schema JSON e prova Ollama italiano | Completata |
| 06 | studio/editorial | 04, 05 | Bozza completa e capitoli validi | Completata |
| 07 | studio/thumbnails | 03, 05 | Tre proposte e verifica qualità prima dell'integrazione | Completata |
| 08 | studio/jobs | 02–07 | Riutilizzo analisi, annullamento e ripresa | Completata |
| 09 | studio/api | 08 | Endpoint testati, streaming compreso | Completata |
| 10 | studio | 09 | Avvio CLI e diagnostica | Completata |
| 11 | web | 10 | Flusso completo dal browser | Completata |
| 12 | scripts | 11 | Installazione ripetibile e pacchetto pulito | Completata |
| 13 | tests | 12 | Collaudo integrato e misure Mac | Prove Linux svolte, Mac da verificare |

Per le fasi 04, 05 e 07 separare la prova tecnica dall'integrazione. Se manca l'hardware di riferimento, registrare «da verificare sul Mac». Se il metodo gratuito fallisce i criteri concordati, sospendere la relativa implementazione e riportare i risultati. In particolare, chiarire prima della 07 se serve sintetizzare scene nuove oppure se è accettabile comporre graficamente materiale reale.

## Prompt per ripartire

> Riprendi YT Studio dal branch corrente. Leggi STATO.md e le guide indicate. Completa solo la prima unità da fare, con i suoi test. Aggiorna direttamente i file e lo stato del progetto. Indica cosa funziona ora, quali prove restano e la prossima unità.

## Registro da compilare

Per ogni consegna annotare versione, sistema operativo, file modificati, comandi eseguiti, esito, eventuale blocco e primo passo successivo. Non segnare superata una prova con modello reale se è stato usato un simulatore.

### 0.2 · 14 dicembre 2026

Creati pyproject.toml, .gitignore, studio/__init__.py, studio/core/{__init__,errors,schemas,settings}.py e tests/test_core.py. Aggiornate le guide. Su Linux con Python 3.12.16, Pydantic 2.13.4 e pytest 9.2.0, installazione locale con python -m pip install -e '.[dev]' --no-build-isolation --no-deps dopo aver predisposto le dipendenze. Con python -m pytest -q sono passati 23 test. Un avviso di deprecazione proviene dal plugin esterno AnyIO. Percorso macOS simulato, verifica sul Mac ancora da eseguire. Nessun server o modello avviato.

### 0.3 · 14 dicembre 2026

Aggiunti studio/library/{__init__,paths,catalog,writer}.py e tests/test_library.py. Aggiornati pyproject.toml e guide. Pillow effettua la decodifica di controllo del JPEG. Su Linux con Python 3.12 e Pillow 13, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q ha superato 39 prove, di cui 16 nuove. Verificare su macOS anche i nomi Unicode e i volumi esterni. Lock di scrittura condiviso tra thread dello stesso processo. La qualità grafica sarà verificata nell'unità 07.

### 0.4 · 14 dicembre 2026

Aggiunti studio/media/{__init__,runner,probe,audio,frames}.py e tests/test_media.py. Aggiornati guida, versione e registro. Su Linux, FFmpeg 7.1.6 e Python 3.12, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q ha superato 47 prove. Verificati anche 500 ms di ritardo, orientamento, pixel non quadrati, fine video e duplicati. Da provare su macOS con i codec della raccolta.

### 0.5 · 14 dicembre 2026

Aggiunti studio/speech/{__init__,whisper,normalize,service}.py e tests/test_speech.py. Aggiornati guida, versione e registro. Su Linux con Python 3.12, FFmpeg 7.1.6 e whisper.cpp 1.8.5 Small, eseguito python -m pytest -q con PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 e variabili YT_TEST_VIDEO, YT_TEST_MODEL, YT_TEST_WORD. Superate 62 prove incluse 15 nuove. Senza il campione esterno sono previste 61 prove e una saltata.

Prova reale del motore su video sintetico di 8 secondi con voce italiana e ritardo di 500 ms. Risultato da 500 a 6771 ms. Riconosciuta la parola cartella. Ha sostituito «una fotografia» con «la fotografia». La prova non misura la qualità su musica o parlato naturale. Da completare il collaudo sul Mac di cinque minuti descritto nella guida. Nessuna modifica alla modalità gratuita delle miniature.

### 0.6 · 14 dicembre 2026

Aggiunti studio/llm/{__init__,client,outputs,prompts}.py, tests/test_llm.py, httpx e guide. Le otto prove simulate sono passate. Prova separata con Ollama 0.40.22 CPU Linux, Qwen3 4B Q4_K_M digest 359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7. Tre prove iniziali sul CSV di CONTRATTI.md in 27,3, 23,8 e 37,1 secondi, l'ultima con carico concorrente. Memoria riportata da /api/ps 3,89 GB, non picco del sistema. Tre schemi validi, ma proposte ripetitive e una menzione infondata di Python e pandas. Rafforzate le istruzioni. Prevedere controllo terminologico e revisione dell'autore. Mac non provato.

### 0.7 · 14 dicembre 2026

Aggiunti studio/editorial/{__init__,chunking,generate,chapters,formatting}.py e tests/test_editorial.py, aggiornati guide e versione. Dieci prove mirate superate con modello simulato. Seconda serie di tre esecuzioni del client sul CSV dopo la revisione delle istruzioni, 45,4, 19,4 e 19,7 secondi su CPU Linux con carico variabile. Tre JSON validi ma meno di cinque titoli. Usare il comando di rigenerazione se necessario. La revisione umana resta importante. Nessun test su Mac.

### 0.8 · 14 dicembre 2026

Aggiunti studio/thumbnails/{__init__,brief,references,layouts,render,quality}.py, tests/test_thumbnails.py e documentazione. Scelta la composizione gratuita. Collaudo Linux su clip sintetiche 1080p, 4K e nera, con e senza prompt e riferimento. Per verificare la variante affiancata è stato fornito anche un secondo fotogramma specchiato. Controllate anteprime 320 × 180, ritaglio a piena risoluzione e JPEG 4K. Restano da verificare riprese naturali e font su Mac.

Il test editoriale reale sulla trascrizione di esempio ha generato tre titoli e tre capitoli con tempi 00:00, 00:31 e 01:08. Presente un refuso segnalato dal controllo lessicale. Il modello ha interpretato giallo come verde, corretto in brief.py dando precedenza alle parole esplicite. Per la prossima fase leggere studio/jobs/README.md. Passare alla UI avvisi, opzioni interpretate e possibilità di correggere i testi. Non avviare il modello editoriale senza segmenti.

### 0.9 · 14 dicembre 2026

Unità 08. Implementati store, cache, pipeline e queue in studio/jobs. Aggiunti test_jobs.py e campi per rigenerazione, ritaglio e inserimento foto. Cinque test mirati superati su Linux con elaborazioni simulate e JPEG reali. Comando python -m pytest -q tests/test_jobs.py. Avviare una sola istanza per radice. Una richiesta Ollama già avviata può ritardare la chiusura. Da verificare su Mac.

### 0.10 · 14 dicembre 2026

Unità 09. Implementati i moduli di studio/api, test_api.py, dipendenze FastAPI e python-multipart e guida HTTP. Su Linux 14 test ASGI mirati superati con python -m pytest -q tests/test_api.py. Inclusi intervalli, richieste estranee, upload, bozze e coda. Avvio TCP previsto alla fase 10.

### 0.11 · 14 dicembre 2026

Unità 10. Implementati studio/{__init__,__main__,diagnostics,bootstrap}.py e tests/test_cli.py. Aggiunto Uvicorn e documentato l'avvio effettivo. Su Linux con Python 3.12 installazione editable in ambiente con dipendenze disponibili, versione verificata da fuori progetto. Quattro prove CLI superate con python -m pytest -q tests/test_cli.py. La suite cumulativa comprende anche le 95 prove della versione 0.9 e le 14 della 0.10.

Prova aggiuntiva con server HTTP reale, FFmpeg, whisper.cpp 1.8.5 Small e Ollama locale Qwen3 4B. Su due video sintetici verificati anteprima, conflitto per video errato, salvataggio JPEG, trascrizione e generazione di cinque titoli. Arresto SIGINT con codice 0. Resta da controllare la qualità su video reali e macOS. Una richiesta Ollama già inoltrata può ritardare la liberazione del worker anche dopo annullamento.

Per l'unità 11 sostituire la risposta diagnostica alla radice con la UI e mantenere /api/v1/health. Aggiornare test_cli.py perché oggi controlla JSON alla radice. Includere le risorse web nel pacchetto. Non esporre la raccolta come directory statica.

### 0.12 · 14 dicembre 2026

Unità 11. Implementati i file di web, incluso mark.svg, e la distribuzione degli asset tramite bootstrap.py e pyproject.toml. Opzioni grafiche manuali in core, jobs e thumbnails. Aggiornati test_cli.py e test_browser.py e guide. Su Linux prove Playwright separate con Chromium 143 e WebKit 26.5 su clip temporanee, 1440 e 390 px. Verificati cambio video, conservazione bozza, copia o selezione manuale, generazione e salvataggio JPEG e confronto prima della sostituzione. Verificata anche la presenza delle risorse web nella wheel. Prove native su Safari e Chrome macOS da svolgere. I testi manuali non sopravvivono al ricaricamento della pagina.

### 0.13 · 14 dicembre 2026

Unità 12. Implementati check_macos.sh, setup.sh, models.sh, start.sh, requirements.lock e package.py. Aggiornati guida iniziale e test_scripts.py. Prova Linux su estrazione in un percorso con spazi. Installazione ripetuta due volte da pacchetti locali scaricati, pip check riuscito. Riuso di Whisper Small e Qwen3 4B con verifica degli identificativi, avvio da una directory esterna con radice relativa e spazi, diagnostica completa e arresto regolare. Scaricati separatamente i 19 pacchetti per CPython 3.12 macOS 14 arm64. La macchina di prova non è un Mac. Il download iniziale completo dei modelli tramite script e la ripresa di un trasferimento di rete interrotto rimangono da provare sul dispositivo.

Per l'unità 13 eseguire le prove integrate previste in tests/README.md. I risultati precedenti su Chromium e WebKit non equivalgono a una verifica nativa su Chrome e Safari macOS.

### 0.14 · 14 dicembre 2026

Aggiunti tests/test_end_to_end.py, prove editoriali, rapporto in docs/COLLAUDO.md e voci di distribuzione in scripts/package.py. Aggiornati gestione delle pause e versione cache, integrazione dei capitoli, punteggiatura, annullamento della lettura e protezione dai risultati tardivi nel player. Per ripetere il collaudo vedere tests/README.md. Rimangono le misure native sul Mac e con parlato naturale. La pubblicazione su YouTube resta a cura dell'autore.
