# Unità 02 · raccolta locale

La radice YT è esterna al progetto. Il catalogo deve riconoscere queste voci anche quando mancano e mostrarne lo stato.

| Percorso relativo | Azione iniziale |
| --- | --- |
| Videos/Uploaded/ | Sfogliare i video già pubblicati e selezionarli |
| Videos/Screen/ | Riprodurre registrazioni dello schermo |
| Videos/Face/ | Riprodurre riprese della videocamera |
| Videos/intro.mp4 e Videos/outro.mp4 | Controllare presenza e riprodurre separatamente |
| Music/ | Ascoltare le tracce |
| Links/ | Aprire i collegamenti Internet in una nuova scheda |
| Images/Miniatures/ | Visualizzare, usare come riferimento e salvare la scelta |

- `links.py` legge fino a 64 KiB per collegamento in `Links` e nelle sue sottocartelle. Accetta file `.url` e `.webloc` con indirizzi HTTP o HTTPS senza credenziali. Il server non contatta il sito e non esegue file del sistema operativo.
- `paths.py` verifica ogni accesso dentro le voci ammesse. Rifiutare percorsi assoluti forniti via HTTP, risalite e link simbolici. Ricontrollare il percorso prima dell'apertura.
- `catalog.py` implementa list_children, get_asset e refresh. Scansione progressiva, cartelle annidate, ordinamento naturale, file nascosti esclusi. La versione rapida include percorso relativo, dimensione e mtime_ns. Per le cache persistenti aggiungere hash del contenuto calcolato a blocchi.
- `writer.py` riceve video, JPEG verificato e facoltativa versione della destinazione confermata. Calcola il nome con Path.stem. Se manca Images/Miniatures chiedere il consenso alla creazione. Scrivere un temporaneo nella stessa directory, pubblicare senza rimpiazzare file esistenti di default. Per sostituire, ricontrollare la versione confermata sotto lock e usare os.replace. Rimuovere i temporanei anche su errore.

Nessuna cancellazione, rinomina o modifica dei video. Il client non sceglie la destinazione. **Prova** due video in cartelle diverse con nome a.b.mp4 producono un conflitto visibile su a.b.jpg. Provare anche accenti, permessi negati e link esterni.


## Interfaccia disponibile dalla versione 0.3

```python
from studio.core import Settings
from studio.library import Catalog, ThumbnailWriter

catalog = Catalog(Settings(yt_root="~/Movies/YT"))
for location in catalog.refresh():
    print(location.relative_path, location.error or "disponibile")
for asset in catalog.list_children():
    print(asset.id, asset.relative_path)
```

Per entrare in una cartella usare `catalog.list_children(asset.id)`. Le otto voci iniziali sono presentate direttamente senza esporre altre cartelle della radice. Conservare una sola istanza per processo. Gli ID sono opachi e temporanei. Usare `catalog.get_asset(id, expected_version)` per controllare la versione, `with catalog.open_file(id, expected_version) as stream:` per la lettura e `catalog.content_hash(id, expected_version)` per SHA-256. Il tipo è dedotto dall'estensione, la verifica dei codec spetta alla fase 03.

Il futuro modulo grafico passerà i byte del JPEG a `ThumbnailWriter(catalog).save(video, jpeg)`. Il risultato è un Asset. Se la cartella manca, chiedere conferma prima di ripetere con `create_dirs=True`. Su TARGET_EXISTS mostrare l'anteprima tramite details["target_id"]. Solo dopo conferma passare il valore di details["target_version"] come expected_target_version. Se la versione cambia, interrompere e aggiornare l'anteprima.

La pubblicazione iniziale usa un hard link per evitare sovrascritture concorrenti. Serve un filesystem POSIX con supporto agli hard link, come APFS. Su volumi incompatibili il salvataggio fallisce senza sostituire file. La sostituzione è serializzata tra i thread del server singolo. Programmi esterni non partecipano al lock. Il controllo JPEG verifica decodifica, peso e limite di pixel. La risoluzione di esportazione e la qualità restano responsabilità della fase 07.

## Windows · W02 e W03

[Piano di integrazione](../../docs/README.md#integrazione-windows) · implementato su Windows 11 x64.

1. In W02 isolare in paths.py le operazioni POSIX. In catalog.py adattare elenco, apertura binaria e controllo della versione. Su Windows verificare i componenti del percorso e l'identità del file aperto tramite handle. Rifiutare nomi riservati, flussi alternativi, link e giunzioni che aggirano la radice. Provare anche lo scambio di una directory tra controllo e apertura.
2. In W03 adattare writer.py. Creare il temporaneo nella sola cartella `Images/Miniatures`, chiuderlo prima della pubblicazione e garantire la creazione atomica senza sovrascrittura. Ricontrollare versione del video e destinazione prima della sostituzione confermata. Provare accessi concorrenti, nomi che differiscono solo per maiuscole e file occupato. Verificare la pulizia dopo errore.

**W02 · implementato.** windows.py protegge gli antenati con handle Win32. La lettura verifica il tipo, gli attributi e la versione dal file aperto. Sono ammessi percorsi locali.

**W03 · implementato.** Su Windows la prima pubblicazione usa rename senza sostituzione. Per sovrascrivere serve la versione confermata. Il temporaneo resta nella cartella protetta.
