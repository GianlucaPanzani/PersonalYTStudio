# Contratti condivisi v1

Nomi JSON in snake_case. Tempi interi in millisecondi dall'inizio della riproduzione, intervalli con estremo finale escluso. UTF-8. Identificatori opachi generati dal server. I dati seguenti sono esempi fittizi.

```json
{
  "asset": {"id":"v1","version":"rev1","relative_path":"Videos/Screen/Lezione.01.mp4","kind":"video","duration_ms":90000,"width":1920,"height":1080},
  "segments": [
    {"id":"s1","start_ms":0,"end_ms":31000,"text":"Vediamo come importare il file CSV."},
    {"id":"s2","start_ms":31000,"end_ms":68000,"text":"Controlliamo le colonne vuote."},
    {"id":"s3","start_ms":68000,"end_ms":90000,"text":"Salviamo la tabella pulita."}
  ],
  "draft": {
    "titles":["Come pulire un CSV in tre passaggi","Dal CSV alla tabella pulita","CSV con colonne vuote? Ecco come controllarle","Importare, verificare e salvare un CSV","Pulizia di un CSV passo per passo"],
    "summary":"Importiamo un CSV, controlliamo le colonne vuote e salviamo il risultato.",
    "chapters":[
      {"segment_id":"s1","start_ms":0,"label":"Importazione del CSV"},
      {"segment_id":"s2","start_ms":31000,"label":"Controllo delle colonne vuote"},
      {"segment_id":"s3","start_ms":68000,"label":"Salvataggio della tabella"}
    ],
    "warnings":[]
  }
}
```

Per l'utente l'ultimo intervallo è 01:08–01:30. Nel testo da incollare in YouTube inserire il riepilogo, una riga vuota e le righe seguenti.

```text
00:00 Importazione del CSV
00:31 Controllo delle colonne vuote
01:08 Salvataggio della tabella
```

## Oggetti di lavoro

| Tipo | Campi e vincoli |
| --- | --- |
| Asset | Come sopra. Per l'elenco iniziale sono ammessi metadati tecnici nulli. kind comprende folder, video, audio, image, link e other |
| Transcript | asset_id, version, language, model, segments ordinati, warnings |
| JobRequest | asset_id, version, task (prompt, editorial o thumbnails), language, prompt facoltativo, reference_ids facoltativi, selected_title facoltativo, part facoltativo per editorial, screenshots e person_ids per prompt |
| Job | id, task, asset_id, version, state, stage, progress opzionale tra 0 e 1, result opzionale, error opzionale |
| Candidate | id, job_id, asset_id, version, frame_ms, layout, headline, preview_url, warnings |
| Result | Per prompt restituisce document_id e image_count, per editorial restituisce draft, per thumbnails restituisce candidates. Mai percorsi assoluti |
| Error | code stabile, message in italiano, retryable booleano, details facoltativi senza contenuto privato |

Per `prompt`, `screenshots` abilita i cinque fotogrammi. `reference_ids` contiene fino a cinque riferimenti e `person_ids` identifica i ritratti tra questi. `prompt` contiene fino a 1000 caratteri di istruzioni aggiuntive.

Per `editorial`, omettere `part` per generare tutti i testi. Con `titles`, `description` o `chapters` il browser aggiorna solo la parte richiesta. Durante la trascrizione `progress` indica la frazione di audio elaborata. Le pause e il riuso della cache possono produrre salti.

Stati ammessi: queued → running → succeeded, failed o cancelled. Da queued è possibile annullare. Un lavoro interrotto per chiusura passa a failed con codice INTERRUPTED al riavvio. I risultati restano associati alla versione iniziale. Il cambio di selezione non li trasferisce al video nuovo.

## Windows · W02–W06

[Piano di integrazione](README.md#integrazione-windows) · da eseguire.

Mantenere `relative_path` con separatore `/` anche per una raccolta su un'altra unità. Per esempio, da `E:\YT\Videos\Screen\Caffè 01.mp4` restituire solo `Videos/Screen/Caffè 01.mp4`. Il browser usa ID e versione. Escludere lettere di unità, percorsi UNC e nomi dei file temporanei anche dai dettagli degli errori. Verificare che un cambio di versione durante la conferma del salvataggio produca `ASSET_CHANGED`.
