# Unità 07 · copertine

Prima di sviluppare, risolvere la scelta in [fattibilità](../../docs/FATTIBILITA.md). La proposta seguente copre la composizione grafica. Una richiesta di scene originali da prompt richiede una valutazione diversa. Se la prova gratuita non è soddisfacente, documentarlo e fermarsi prima dell'integrazione.

## Dalla selezione alle proposte

1. `references.py` accetta zero o più riferimenti dal catalogo o dalla cache temporanea. Validare effettivo formato JPEG/PNG, dimensioni e numero di pixel prima della decodifica, correggere orientamento e rimuovere metadati. Ricavare palette e distribuzione dei contrasti. Per impostazione iniziale usare i riferimenti come ispirazione cromatica. Inserire una foto nella composizione solo su scelta esplicita.
2. `brief.py` converte il prompt in un insieme chiuso di opzioni per colore, posizione, enfasi e testo. Mostrare l'interpretazione modificabile. Senza prompt usare titolo selezionato o composizione senza testo. Con modello indisponibile offrire controlli manuali.
3. `layouts.py` propone tre varianti distinte. A usa un fotogramma a pieno formato con sfumatura e testo laterale. B accosta due momenti del video con titolo breve. C mette un dettaglio su fondo colorato con una parola chiave. Non coprire il soggetto e lasciare libero l'angolo inferiore destro per la durata.
4. `render.py` usa Pillow con font locale dotato di accenti italiani. Impaginare in coordinate relative, misurare il testo, ridurre il corpo o richiedere un titolo più corto. Produrre anteprime leggere e renderizzare il prescelto a 3840 × 2160, RGB sRGB, JPEG di alta qualità. Mantenere proporzioni e consentire lo spostamento del ritaglio.
5. `quality.py` riapre il JPEG, controlla formato, dimensioni, peso sotto 50 MB e testo dentro i margini. Segnala ogni ingrandimento del materiale e propone un riquadro più piccolo su sfondo grafico. Se la qualità visiva è insufficiente, richiede un altro fotogramma o una fonte migliore. Passare solo il risultato verificato a library/writer.py.

## Prova di accettazione

Usare un tutorial con schermate a 1080p, una ripresa 4K e una clip scura. Per ciascuno provare con e senza immagini e prompt. Valutare anteprime da 320 × 180, leggibilità, varietà e fedeltà. Ispezionare al 100% dettaglio e artefatti. Non considerare sufficiente il conteggio dei pixel. Se mancano frame validi segnalare il limite senza presentare tre copie quasi identiche.

## Uso dalla versione 0.8

Scelta confermata per il progetto personale: composizione locale con Pillow. Nessun servizio di generazione immagini, credito o account. Il modello Ollama facoltativo interpreta solo alcune scelte grafiche. Senza modello si possono indicare colore, lato, grassetto e scritta tra virgolette. I comandi italiani espliciti hanno precedenza. Non vengono create nuove scene.

```python
from studio.media import probe
from studio.library import ThumbnailWriter
from studio.thumbnails import propose, interpret

video = probe(catalog, asset)
brief, notes = interpret("Pulire un CSV", 'Testo giallo a sinistra "CSV puliti"')
print(brief, notes)
items = propose(catalog, video, "demo", brief=brief, center=(0.5, 0.5))
for item in items:
    print(item.candidate.layout, item.candidate.warnings)
    # item.preview è una immagine Pillow 960 × 540
# Solo dopo la scelta dell'utente, con indice scelto:
# result = items[indice].save(ThumbnailWriter(catalog), asset, create_dirs=True)
```

Per personalizzare ricreare Graphic con i campi modificati, quindi richiamare propose. center è una coppia tra zero e uno per spostare il ritaglio. Controllare l'anteprima per verificare che la scritta non copra il soggetto. Nessun rilevamento automatico dei volti. Il font può essere specificato con font_path. Si cercano Arial Bold su Mac e DejaVu Sans Bold su Linux.

Passare references come lista di oggetti ottenuti con from_catalog(catalog, asset_immagine) o read_reference(byte_immagine). Il riferimento con il contrasto maggiore guida il colore automatico. Solo insert_reference=True usa la prima foto nel pannello B. A usa la sfumatura, B richiede due immagini, C usa un riquadro e, per scritte oltre tre parole, la parola più lunga. A e B usano il colore scelto per la scritta, C per lo sfondo. Un titolo troppo lungo può escludere una variante. Se ci sono pochi candidati scegliere fotogrammi manualmente con frame_at e passarli tramite frames.

La classe Proposal conserva le immagini in memoria per il rendering finale. Il modulo jobs dovrà conservare solo i risultati necessari e rilasciarli dopo la scelta o l'annullamento. jpeg() rigenera la variante selezionata in 4K. Per sostituire un file esistente passare expected_target_version a save solo dopo conferma come descritto in [library](../library/README.md). Il ridimensionamento non recupera il dettaglio mancante.

## Windows · W05

[Piano di integrazione](../../docs/README.md#integrazione-windows) · completato su campione sintetico.

In render.py cercare un carattere grassetto disponibile nella cartella Fonts di Windows e provare anche il caso in cui manchi. Controllare le metriche sulle tre varianti con lettere accentate e titoli lunghi. Verificare leggibilità, margini e riapertura del JPEG dopo il salvataggio di W03.

**W05 · implementato.** La ricerca su Windows prova Arial, Segoe UI e Calibri in grassetto. Controllate tre varianti a 320×180 e tre esportazioni a 3840×2160.
