# Unità 01 · fondamenta

Implementata nella versione 0.2. Il pacchetto usa Python 3.12 e Pydantic 2.

| File | Compito |
| --- | --- |
| settings.py | Settings con yt_root da CLI, cache separata, lingua it, URL Ollama solo loopback, modello qwen3:4b e percorso del modello audio |
| schemas.py | Tipi Pydantic dei [contratti](../../docs/CONTRATTI.md), enumerazioni e validazione degli intervalli |
| errors.py | Errori applicativi indipendenti da HTTP, per esempio ROOT_INVALID, ASSET_CHANGED, NO_SPEECH e MODEL_UNAVAILABLE |
| __init__.py | Esportazioni pubbliche senza effetti collaterali |

## Esempio

```python
from studio.core import Settings, StudioError

try:
    config = Settings(yt_root="~/Movies/YT")
    print(config.cache_dir)
except StudioError as exc:
    print(exc.message)
```

Il futuro comando serve passerà il valore di --root a yt_root. La cartella deve già esistere. cache_base può essere sostituita nei test. cache_dir è specifica per radice e non viene creata dalla validazione. Il modello audio viene indicato con whisper_model, senza verificare la presenza dei pesi fino alla diagnostica.

Usare Error.model_validate(exc) per tradurre StudioError in un oggetto serializzabile. I percorsi relativi in Asset sono verificati sintatticamente. La risoluzione e i controlli sui link spetteranno a library. Transcript richiede segmenti univoci e senza sovrapposizioni. Le regole YouTube specifiche per i capitoli saranno applicate in editorial.

## Windows · W02

[Piano di integrazione](../../docs/README.md#integrazione-windows) · implementato su Windows 11 x64.

In settings.py proporre `%LOCALAPPDATA%\YTStudio\Cache` e `%LOCALAPPDATA%\YTStudio\Models\ggml-small.bin` come percorsi predefiniti. Mantenere le opzioni esplicite e i valori macOS. Provare profilo con accenti, variabile assente e raccolta su un'altra unità. Rifiutare la sovrapposizione tra raccolta e cache anche tramite una giunzione.

**W02 · implementato.** I valori predefiniti Windows usano LOCALAPPDATA e, se assente, AppData/Local nel profilo.
