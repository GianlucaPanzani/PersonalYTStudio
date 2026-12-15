# Architettura e responsabilità

Leggere insieme a [contratti](CONTRATTI.md) e [fattibilità](FATTIBILITA.md).

## Percorso di una richiesta

1. Il comando di avvio riceve la radice YT. Il server crea un catalogo e serve pagina e API sulla stessa origine. Il browser riceve identificatori opachi e percorsi relativi.
2. Alla selezione, il browser richiede metadati e flusso video. Il backend serve solo i byte richiesti. Il riproduttore può saltare a un capitolo senza trasferire l'intero file.
3. «Genera» avvia un lavoro per tutti i testi o per la sola parte selezionata. Il coordinatore verifica la versione del file, estrae l’audio e trascrive il parlato. Il modello prepara un riassunto strutturato, poi genera titoli, descrizione e capitoli con richieste separate. I capitoli usano anche i segmenti originali con i rispettivi orari. Il browser riceve una bozza modificabile.
4. «Genera miniature» avvia un lavoro indipendente. Usa il video, eventuali riferimenti, il prompt e, se presente, il titolo scelto. L'assenza di audio non impedisce di creare una copertina. Il browser riceve anteprime leggere.
5. Il clic su «Salva» lega il candidato al video corrente e ne verifica la versione. Il modulo grafico produce il JPEG finale in cache. Il catalogo lo pubblica nella cartella consentita.
6. «Copia» opera nel browser. Nessun accesso all'account YouTube.

## Regole per le dipendenze

Il punto di avvio costruisce i servizi e li passa alle API. Le API invocano catalogo e coordinatore. Il coordinatore passa percorsi già verificati agli strumenti media e audio. Il modulo editoriale riceve segmenti e un client LLM. Quello grafico riceve fotogrammi e indicazioni. Solo il catalogo risolve percorsi e scrive nella raccolta. Tutti usano i tipi di core. I moduli di elaborazione ignorano HTTP e SQLite.

Un solo processo server e un solo lavoro pesante per volta sul Mac da 16 GB. Le richieste di navigazione restano reattive grazie a un esecutore separato. Terminare il processo di trascrizione prima dell'inferenza testuale. Nessun Redis, Docker o servizio di autenticazione necessario per il caso personale.

## Esempio di invalidazione

Cambiare il testo della copertina rigenera solo le varianti. Cambiare il modello di trascrizione invalida trascrizione e testi derivati. Cambiare il video durante un lavoro rende il risultato obsoleto. Se due video hanno lo stesso nome base, mostrare il conflitto prima di sostituire la miniatura.

## Integrazione Windows

**W01–W08 · implementazione e collaudo Windows.** Le prove sono state eseguite su un PC Windows 11 x64 con CPython 3.12, PowerShell e raccolta locale NTFS. Verificare a parte altri volumi e condivisioni di rete prima di dichiararli compatibili. Conservare il percorso macOS e le prove Linux. Vedi [dipendenze](FATTIBILITA.md#dipendenze-per-windows) e [avanzamento](../STATO.md#windows).

| Passo | Dopo | Intervento | Risultato verificabile |
| --- | --- | --- | --- |
| W01 | — | Preparare l'[ambiente](../scripts/README.md), completare il lock per Windows e separare le prove Bash | In un ambiente nuovo pip installa progetto e gruppo dev. `pip check` passa. Registrato il primo esito di pytest |
| W02 | W01 | Adattare [configurazione](../studio/core/README.md) e [catalogo](../studio/library/README.md). Isolare le chiamate POSIX | La CLI si importa. Il catalogo legge un video con spazi e accenti e rifiuta i collegamenti esterni |
| W03 | W02 | Adattare la [scrittura](../studio/library/README.md) e controllare la [cache](../studio/jobs/README.md) | Primo salvataggio, conflitto e sostituzione confermata funzionano. Un file occupato resta integro |
| W04 | W03 | Adattare il passaggio dei file a [FFmpeg e ffprobe](../studio/media/README.md) | Durata, ricerca, fotogrammi e audio corretti su clip sintetica. Annullamento senza file bloccati |
| W05 | W04 | Provare [Whisper](../studio/speech/README.md), [Ollama](../studio/llm/README.md), [testi](../studio/editorial/README.md) e [font](../studio/thumbnails/README.md) | Trascrizione italiana, bozza e tre varianti leggibili. Senza modelli restano disponibili testi manuali e miniature da fotogrammi |
| W06 | W05 | Collegare [avvio](../studio/README.md), [API](../studio/api/README.md), coda e [pagina](../web/README.md) | Dal browser si cerca nel video, si copia la bozza e si salva il JPEG. Dopo il riavvio si recupera lo stato dei lavori |
| W07 | W06 | Affiancare gli [script PowerShell](../scripts/README.md) a quelli Bash | Installazione e secondo avvio dalla cartella del progetto, senza Bash |
| W08 | W07 | Eseguire i [test](../tests/README.md) e compilare il [rapporto](COLLAUDO.md#collaudo-windows) | Esiti distinti per sistema e per prove simulate, reali o mancanti. Pubblicare le istruzioni verificate nel README |

Eseguire i test del modulo già durante ogni passo. Se una protezione del catalogo non è riproducibile, sospendere la funzione interessata e documentare il caso prima di proseguire.
