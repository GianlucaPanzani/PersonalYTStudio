# Collaudo YT Studio 0.14 · 14 dicembre 2026

## Cosa è stato provato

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

## Suite sullo ZIP estratto

124 test superati in 171,68 secondi su Linux. Resta da ripetere la prova manuale completa in Chromium con i modelli reali dopo un errore di Ollama durante le prove concorrenti.
