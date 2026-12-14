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
