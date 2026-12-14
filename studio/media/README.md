# Unità 03 · trattamento dei media

- `probe.py` esegue ffprobe in JSON, legge stream, durata, rotazione, risoluzione e presenza audio. Distinguere durata sconosciuta, assenza di audio e file illeggibile.
- `audio.py` estrae con FFmpeg una traccia WAV PCM signed 16 bit, mono, 16 kHz, senza video. Rispettare l'offset del primo campione rispetto alla timeline video. Se vi sono più tracce dichiarare quale è stata usata.
- `frames.py` campiona fotogrammi distribuiti nel tempo, corregge orientamento e rapporto pixel. Scarta nero, sfocatura evidente e duplicati. Classifica anteprime ridotte e riestrae a piena risoluzione solo i candidati migliori.
- `runner.py` centralizza argomenti come lista senza shell, limiti di tempo, interruzione, codici d'uscita e pulizia dei file nella cache del lavoro.

Entrano file aperti o percorsi verificati dal catalogo. Escono metadati, audio temporaneo e coppie tempo/immagine. Limitare FFmpeg a input locali autorizzati, escludere playlist e URL. Nessun ricampionamento del video originale.

**Prova** Generare clip sintetiche a colori diversi con e senza audio. Controllare dimensioni, frequenza del WAV, primo e ultimo fotogramma e allineamento con audio ritardato. Un codec non supportato dal browser non deve impedire l'analisi quando FFmpeg lo decodifica.

## Uso dalla versione 0.4

Installare FFmpeg con ffprobe (testato con 7.1.6). Su Mac con Homebrew usare `brew install ffmpeg`. Partendo da Settings, Catalog e un Asset video già selezionato:

```python
from studio.media import probe, extract_audio, best_frames, frame_at

video = probe(catalog, asset)
print(video.duration_ms, video.width, video.height, video.tracks)
if video.tracks:
    with extract_audio(catalog, video, settings.cache_dir) as audio:
        print(audio.path, audio.track.index, audio.track.offset_ms)
frames = best_frames(catalog, video, samples=12, limit=3)
```

Il WAV esiste solo dentro il blocco with. L'indice opzionale track_index è quello globale di ffprobe. I tempi delle tracce sono relativi al primo stream video senza copertina. Il WAV non include il ritardo iniziale. La fase 04 deve sommare offset_ms una volta sola. Per sorgenti senza durata usare frame_at con un tempo noto. Frame.time_ms è l'istante di ricerca richiesto, non il timestamp esatto del fotogramma decodificato. Le euristiche di nitidezza e somiglianza possono scartare schermate molto uniformi. Per scegliere manualmente usare frame_at(catalog, video, 0).image.

Le operazioni accettano cancel come threading.Event. Su POSIX runner apre il descrittore tramite il catalogo, passa /dev/fd al processo e limita formati e protocolli. Non sono incluse playlist o risorse remote. Le prove usano clip sintetiche temporanee.

## Windows · W04

[Piano di integrazione](../../docs/README.md#integrazione-windows) · completato su NTFS.

In runner.py mantenere il passaggio del descrittore sui sistemi POSIX. Su Windows provare un ingresso che permetta la ricerca nel video e conservi l'identità verificata dal catalogo. Valutare una copia privata dal flusso aperto se necessaria, misurando spazio e durata. Evitare di riaprire un percorso non protetto. Mantenere i limiti su protocolli e formati. Provare ffprobe, ricerca verso la fine, audio ritardato e annullamento. Verificare che il video sia subito rinominabile.

**W04 · implementato.** Catalog.media_input fornisce il percorso locale mentre gli handle impediscono scrittura e sostituzione. FFmpeg può cercare nel video senza copiarlo. Sul sistema di prova aggiungere alla sessione PowerShell la cartella bin della build in `.cache\ffmpeg`.
