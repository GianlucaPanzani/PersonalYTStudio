# Unità 04 · dal parlato ai segmenti

- `whisper.py` avvia whisper-cli sul WAV e richiede segmenti JSON con tempi. Verificare i flag nella versione installata. Iniziare con small multilingue, lingua italiana modificabile. Evitare i pesi solo inglesi.
- `normalize.py` converte gli offset in millisecondi, applica una sola volta l'offset audio, ricompone eventuali blocchi e assegna ID stabili. Eliminare duplicati di confine, segnalare anomalie e scartare segmenti fuori durata.
- `service.py` restituisce Transcript al coordinatore. Con audio assente, silenzio o musica senza parlato attendibile restituire un avviso e nessuna bozza automatica.

Trascrivere una sola volta per versione, traccia, modello e lingua. Per file lunghi usare blocchi con origine temporale esplicita, breve sovrapposizione e controllo di duplicati. Non caricare tutta la forma d'onda in Python.

**Prova** Confrontare su un campione italiano di cinque minuti nomi tecnici, numeri e cinque cambi di argomento con tempi annotati a mano. Registrare errori e durata su Mac. Per test automatici usare JSON sintetico con offset noti, anche oltre un'ora. Il simulatore verifica il parser, non la qualità del riconoscimento.

## Uso dalla versione 0.5

Richiede FFmpeg, ffprobe, whisper-cli e pesi multilingue. In ambiente di prova è stato compilato whisper.cpp 1.8.5 e verificato il JSON prodotto con -oj e -of. Per macOS con Homebrew, procedura proposta da verificare sul Mac:

```bash
brew install ffmpeg whisper-cpp
whisper-cli --help
mkdir -p "$HOME/.local/share/YTStudio/models"
curl --fail --location --output "$HOME/.local/share/YTStudio/models/ggml-small.bin" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin
shasum "$HOME/.local/share/YTStudio/models/ggml-small.bin"
```

Confrontare il risultato con il valore pubblicato per [small](https://github.com/ggml-org/whisper.cpp/tree/master/models), verificato sul campione usato per il test, 55356645c2b361a969dfd0ef2c5a50d530afd8d5. Download iniziale di circa 466 MiB. Il programma non effettua download. Per cambiare modello impostare Settings(yt_root=..., whisper_model=...) e per indicare un eseguibile esplicito passare engine=WhisperCLI(settings.whisper_model, executable=...) al servizio.

```python
from studio.speech import SpeechService

service = SpeechService(settings, catalog)
transcript = service.transcribe(asset)
for segment in transcript.segments:
    print(segment.start_ms, segment.end_ms, segment.text)
for warning in transcript.warnings:
    print(warning)
```

Passare un Asset video ottenuto dal catalogo. Sono disponibili track_index, language e cancel come nella fase 03. Il modulo service estrae un WAV temporaneo e lo legge un secondo alla volta. Suddivide in finestre di 600 secondi sovrapposte di 2. Il file WAV completo occupa circa 115 MB per ora sul disco. whisper.py invoca il modello su ogni blocco udibile. normalize.py tratta gli offsets JSON come millisecondi, corregge i confini, applica il ritardo audio e genera ID consecutivi. I duplicati parziali sono riconosciuti per parole coincidenti. Riformulazioni e differenze di punteggiatura possono richiedere revisione.

La cache privata in settings.cache_dir/speech contiene testo in chiaro e tempi. La chiave comprende SHA-256 del video, versione, traccia, modello, lingua e parametri dei blocchi. Svuotare questa sottocartella a servizio fermo per eliminare i testi. La fase 08 dovrà includerla nella pulizia unificata. Vengono rimossi i temporanei anche su interruzione.

Se segments è vuoto, mostrare warnings e non avviare la fase editoriale. Il controllo esclude silenzio, annotazioni musicali note e segmenti vuoti. Musica, rumori e parlato debole possono comunque generare errori. Non è un classificatore musicale. La prova in italiano ha usato una voce sintetica breve, resta da eseguire il collaudo con parlato naturale di cinque minuti su Mac.

Dalla versione 0.14 il lettore separa le regioni di parlato quando rileva almeno quattro secondi interi di campioni digitali nulli. Mantiene l'offset di ciascuna regione. Il rumore ambientale o la musica non equivalgono a silenzio digitale. L'impronta del video viene interrotta se si annulla il lavoro.

## Windows · W05

[Piano di integrazione](../../docs/README.md#integrazione-windows) · completato su campione sintetico.

Verificare in whisper.py la chiamata a `whisper-cli.exe` con argomenti separati e percorsi con spazi. In service.py controllare la chiusura del WAV prima della lettura esterna e la pulizia dei temporanei dopo annullamento. Con small multilingue confrontare parola attesa, accenti e tempi su una registrazione italiana.

**W05 · implementato.** whisper-cli.exe 1.8.5 e Small multilingue verificati su voce sintetica italiana anche in un percorso con spazi e accenti. Il lettore JSON accetta UTF-8 con BOM e nomi con più punti.
