# Unità 11 · interfaccia italiana

Una pagina locale senza compilazione JavaScript. Schermo di riferimento da 15 pollici. Barra in alto con raccolta attiva e stato dei motori. A sinistra cartelle e ricerca. Al centro player e tempi. A destra schede «Testi» e «Miniature». Su finestre strette impilare i pannelli mantenendo il player accessibile.

| File | Responsabilità |
| --- | --- |
| index.html | Struttura semantica, controlli con etichette, dialogo di conferma |
| styles.css | Tema scuro neutro, evidenza della selezione, focus visibile, adattamento a schermi stretti |
| api.js | Richieste relative, token, errori, polling con intervallo crescente e arresto a fine lavoro |
| app.js | Stato corrente per asset e versione, avvio, cambio selezione, avvisi per modifiche non salvate |
| explorer.js | Cartelle, ricerca, aggiornamento, collegamenti Internet e voci mancanti |
| player.js | Video, audio, immagini e salto al tempo di un capitolo |
| editorial.js | Titoli copiabili singolarmente, descrizione modificabile, intervalli cliccabili e copia completa |
| thumbnails.js | Riferimenti, prompt, parametri grafici, confronto, selezione, conferma e salvataggio |

## Percorso di prova

Aprire Videos/Screen, scegliere Lezione.01.mp4 e controllare il primo fotogramma. Scegliere «Tutti i testi» e premere «Genera». Controllare le fasi e la percentuale durante la trascrizione. Se la trascrizione è in cache, la fase può passare subito al riassunto. Selezionare il secondo titolo e copiarlo. Correggerlo a mano, scegliere «Solo descrizione» e verificare che «Genera» conservi il titolo corretto. Ascoltare un capitolo cliccandone l'orario, correggere il testo e copiare la descrizione completa. Se il browser nega gli appunti, selezionare il testo e mostrare la scorciatoia ⌘C.

Passare a «Miniature». Visualizzare il titolo scelto come modificabile, aggiungere facoltativamente riferimenti e prompt, confrontare le proposte anche in piccolo. Mostrare nome di destinazione e avvisi prima di «Salva miniatura». Su conflitto mostrare immagine esistente e nuova, con «Annulla» predefinito. Aggiornare l'elenco solo dopo conferma del server.

Proteggere le bozze durante un cambio di video. Ignorare risposte tardive di un'altra selezione. Usare textContent per testo generato e nomi dei file. Supportare tastiera e messaggi di stato accessibili. Verificare su Safari e Chrome.

## Uso dalla versione 0.12

Aprire http://127.0.0.1:8765 dopo l'avvio. Le voci barrate indicano percorsi mancanti. Il pulsante di aggiornamento a sinistra rilegge il catalogo. La ricerca riguarda la cartella aperta. Su schermi piccoli scorrere orizzontalmente la barra delle cartelle. Il player usa i codec del browser, mentre FFmpeg esegue l'analisi anche per alcuni video senza anteprima.

In Testi si può lavorare manualmente senza modelli. Il comando Capitolo inserisce il tempo corrente. Far iniziare il primo capitolo a 00:00. Servono almeno tre capitoli da dieci secondi ciascuno, ultimo incluso. Il pulsante di copia verifica gli intervalli e prepara le righe per YouTube. Se il browser blocca gli appunti usare la finestra con il testo selezionato. Rileggere i suggerimenti automatici prima di pubblicare.

In Miniature il titolo scelto è modificabile separatamente. Caricare fino a cinque immagini JPG o PNG. La prima può essere inclusa esplicitamente. Le opzioni di colore, lato ed enfasi scelte in Stile e ritaglio prevalgono sul prompt. Spostare i cursori e rigenerare per modificare l'inquadratura. Controllare composizione e avvisi prima del salvataggio. I pulsanti piccoli confrontano le varianti. La miniatura salvata non cambia finché non viene confermata una sostituzione.

Le modifiche manuali rimangono nella pagina per ciascun video e versione. Copiarle prima di chiudere o ricaricare. Durante un lavoro è possibile selezionare un altro video. Tornando al primo si ritrovano stato e risultati. I riferimenti caricati e i risultati automatici restano nella cache locale fino alla pulizia. Il menu in alto consente di svuotarla con conferma.

Gli asset statici sono inclusi nella distribuzione Python e serviti sotto /ui. mark.svg è il simbolo del progetto. I percorsi di sistema e le chiavi dei modelli non sono richiesti dal browser.

## Windows · W06

[Piano di integrazione](../docs/README.md#integrazione-windows) · implementato su Windows 11 x64.

In index.html sostituire «File sul tuo Mac» con «File sul tuo computer». Provare con Edge su Windows la ricerca nel video, la copia dei capitoli, l'anteprima e la conferma di sostituzione. Verificare anche la pagina senza modelli e la leggibilità con ridimensionamento del sistema al 125%.

**W06 · implementato.** La dicitura «File sul tuo computer» è comune ai sistemi. Verificati in Edge i formati da 390 e 1440 pixel e la conferma della sostituzione della miniatura.

## Collegamenti

Nella sezione Web scegli «Collegamenti». Ogni voce mostra il nome del file senza estensione e il dominio. Il clic apre il sito in una scheda separata senza trasmettere il riferimento alla pagina locale. Il video selezionato e la bozza rimangono nella scheda di YT Studio. I collegamenti non validi restano visibili e disattivati.
