# Unità 09 · API locali

Usare FastAPI e tipi di core. Prefisso /api/v1. In `app.py` impostare stessa origine, host locale ammesso e controllo di origine e token di sessione per le modifiche. Nessun CORS aperto. Non esporre la cartella YT come directory statica.

| File | Metodo e percorso | Comportamento |
| --- | --- | --- |
| status.py | GET /health | Stato dei componenti e funzioni disponibili |
| assets.py | GET /assets?parent_id=… | Elenco paginato, radice se ID assente |
| assets.py | GET /assets/{id} | Metadati della selezione |
| assets.py | GET o HEAD /assets/{id}/content | Streaming con MIME, Content-Length, Accept-Ranges, 206 e 416 |
| references.py | POST /references | Immagine multipart opzionale, validata e temporanea, restituisce ID |
| jobs.py | POST /jobs | JobRequest, risposta 202 con Job |
| jobs.py | GET /jobs/{id} | Stato e risultato tipizzato |
| jobs.py | GET /jobs/{id}/prompt | Testo per gli appunti nel campo text |
| jobs.py | GET /jobs/{id}/pdf | Download del documento con immagini incorporate |
| jobs.py | POST /jobs/{id}/cancel | Annullamento idempotente |
| editorial.py | POST /draft/validate | Validazione delle modifiche, intervalli e testo copiabile |
| thumbnails.py | GET /candidates/{id}/preview | Anteprima del candidato |
| thumbnails.py | POST /candidates/{id}/save | asset_id, version, eventuale expected_target_version e consenso create_dirs. Restituisce percorso relativo e versione |
| status.py | DELETE /cache | Solo su conferma e senza lavori attivi |

Convertire gli errori in Error dei contratti. Usare 404 per oggetto assente, 409 per conflitto o versione cambiata, 413 per riferimenti troppo grandi, 422 per dati invalidi e 503 per dipendenza mancante. Per conflitto di destinazione fornire la versione necessaria alla conferma.

**Prova** Client di test con servizi simulati, richieste da origine estranea, accesso con ID sconosciuto, range parziali, salvataggio del candidato di un altro video. Nessuna risposta deve esporre la home del Mac.

## Contratto HTTP dalla versione 0.10

L'applicazione si costruisce con create_app(catalog, queue, health, lifespan=...). In questa unità si testa in memoria. Usare l'origine esatta http://127.0.0.1:8765. GET /api/v1/health restituisce components e token. Per POST e DELETE inviare X-Studio-Token con quel valore e Origin uguale all'origine indicata. Il browser gestisce Origin. Il token vale fino al riavvio e non va salvato in URL o log. Le richieste con corpo devono avere dimensione nota. Nessun accesso da altri dispositivi.

- GET /assets restituisce items, total e missing. Parametri parent_id, offset e limit (1–500). Per i video GET /assets/{id} richiede ffprobe. Lo streaming accetta un intervallo di byte singolo anche con estremo aperto o suffisso.
- POST /references usa il campo multipart file. Restituisce id. Aggiungerlo a reference_ids insieme a eventuali ID di immagini della raccolta. Al massimo cinque riferimenti per lavoro.
- POST /jobs riceve asset_id, version e task (editorial o thumbnails). Opzionali language, selected_title, prompt, reference_ids, insert_reference, center (coppia di coordinate normalizzate), refresh. Leggere GET /jobs/{id} fino a succeeded, cancelled o failed. In caso di successo usare result.draft o result.candidates. Solo save scrive nella raccolta.
- POST /draft/validate riceve draft e duration_ms e restituisce clipboard e intervals. DELETE /cache?confirm=true cancella risultati e riferimenti dopo conferma esplicita nella UI.
- Gli errori JSON riportano code, message, retryable e details. Un intervallo non soddisfacibile restituisce 416 e Content-Range. Dopo un riavvio recuperare gli ID correnti della raccolta.

## Windows · W06

[Piano di integrazione](../../docs/README.md#integrazione-windows) · implementato su Windows 11 x64.

In assets.py provare richieste Range valide e fuori limite, salto nel video e disconnessione del browser. Verificare il rilascio del file al termine della risposta. In thumbnails.py provare conflitto, conferma e destinazione occupata. Ispezionare il JSON per escludere percorsi locali e mantenere i codici dei contratti.

**W06 · implementato.** AssetStream chiude esplicitamente il generatore anche quando la connessione si interrompe durante l’invio. Verificati Range, HEAD e risposta 416.

## Collegamenti Internet

Nell'elenco restituito da `GET /api/v1/assets` per `Links` e le sue sottocartelle, le voci con `kind=link` hanno un campo `href` con l'indirizzo HTTP o HTTPS verificato. Il valore è nullo se non è disponibile un indirizzo valido. Il percorso `/content` resta riservato ai media.
