# BKL-051 F06 — tempi di esposizione dal pilota Eagle

Il pianificatore propone i dodici tempi del piano QHY695A secondo
il segnale netto misurato nel pilota. Verifica gli SHA-256 e legge
due flat e due dark appaiati per tempo con lo stesso controllo FITS
del piano photon transfer. Calcola i risultati sul pieno campo e
sulla meta' centrale di entrambi gli assi.

Servono almeno sei tempi crescenti. I primi tre stimano la risposta
lineare. Gli ultimi due, con un rapporto di esposizione di almeno
1,10, devono mostrare un plateau entro lo 0,5%. Il tratto lineare
verificato usa una tolleranza preliminare del 2% e si ferma al primo
scostamento o codice UInt16 estremo. I dodici livelli devono essere
tutti compresi nel tratto campionato. I tempi vengono arrotondati alla
risoluzione dichiarata da Eagle e respinti se coincidono o escono dal
tratto. Controllare sul pilota che il plateau non derivi da una variazione
della sorgente e che la tolleranza preliminare sia adeguata.

L'ingresso JSON ha schema BKL051_QHY695A_EXPOSURE_PILOT_V1, planSha256,
startUtc, endUtc, exposureStepSeconds e levels. Ogni livello fornisce
exposureSeconds, flats e darks, con due righe per tipo. Ogni riga ha
file, sha256 ed exposureSeconds come nel manifesto photon transfer.
Passare l'impronta privata della camera con --camera-id-sha256.
Il rapporto conserva i livelli, le differenze interne alle coppie e
i tempi proposti, senza pubblicare identificativo o fotogrammi.

Due profili sintetici hanno riprodotto tutti e dodici i livelli.
Sono stati collaudati cinque rifiuti. Il formato FITS reale di Eagle,
la stabilita' del pannello e i tempi validi restano da verificare con
la QHY695A. Nessuna acquisizione reale o avvio di PixInsight.
