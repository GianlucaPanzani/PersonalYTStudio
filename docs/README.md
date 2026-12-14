# Architettura e responsabilità

Leggere insieme a [contratti](CONTRATTI.md) e [fattibilità](FATTIBILITA.md).

## Percorso di una richiesta

1. Il comando di avvio riceve la radice YT. Il server crea un catalogo e serve pagina e API sulla stessa origine. Il browser riceve identificatori opachi e percorsi relativi.
2. Alla selezione, il browser richiede metadati e flusso video. Il backend serve solo i byte richiesti. Il riproduttore può saltare a un capitolo senza trasferire l'intero file.
3. «Genera testi» avvia un lavoro. Il coordinatore verifica la versione del file, estrae l'audio, trascrive una volta, chiede al modello proposte ancorate ai segmenti e applica regole temporali. Il browser riceve una bozza modificabile.
4. «Genera miniature» avvia un lavoro indipendente. Usa il video, eventuali riferimenti, il prompt e, se presente, il titolo scelto. L'assenza di audio non impedisce di creare una copertina. Il browser riceve anteprime leggere.
5. Il clic su «Salva» lega il candidato al video corrente e ne verifica la versione. Il modulo grafico produce il JPEG finale in cache. Il catalogo lo pubblica nella cartella consentita.
6. «Copia» opera nel browser. Nessun accesso all'account YouTube.

## Regole per le dipendenze

Il punto di avvio costruisce i servizi e li passa alle API. Le API invocano catalogo e coordinatore. Il coordinatore passa percorsi già verificati agli strumenti media e audio. Il modulo editoriale riceve segmenti e un client LLM. Quello grafico riceve fotogrammi e indicazioni. Solo il catalogo risolve percorsi e scrive nella raccolta. Tutti usano i tipi di core. I moduli di elaborazione ignorano HTTP e SQLite.

Un solo processo server e un solo lavoro pesante per volta sul Mac da 16 GB. Le richieste di navigazione restano reattive grazie a un esecutore separato. Terminare il processo di trascrizione prima dell'inferenza testuale. Nessun Redis, Docker o servizio di autenticazione necessario per il caso personale.

## Esempio di invalidazione

Cambiare il testo della copertina rigenera solo le varianti. Cambiare il modello di trascrizione invalida trascrizione e testi derivati. Cambiare il video durante un lavoro rende il risultato obsoleto. Se due video hanno lo stesso nome base, mostrare il conflitto prima di sostituire la miniatura.
