# BKL-046 · Coppie GO-9433 nelle pose lunghe con saturazione osservata

Si applica il filtro v761 invariato a sei esposizioni HST ACS/WFC da 340 s, usando SCI, DQ ed ERR osservate. Le 11 coppie e il componente primario sono fissati nelle due pose da 10 s prima della misura. Le posizioni vengono proiettate mediante WCS e le traslazioni verificate del rapporto precedente. Si conta una rilevazione del compagno se un picco selezionato cade entro un pixel dalla posizione registrata. [Coppie nelle pose corte](../../bkl046-evidenze-native/go9433-observed-close-pairs/README.md)

| Stato nelle pose lunghe | Casi | Compagni rilevati | Altri picchi selezionati |
| --- | ---: | ---: | ---: |
| Pixel centrale della primaria con DQ 256 | 15 | 15 | 1 |
| Nessun DQ 256 nei due nuclei entro tre pixel | 48 | 43 | 24 |
| Esclusi al bordo | 3 | | |

I 15 casi con DQ 256 al centro della primaria rappresentano quattro coppie. Una di esse compare in tutte e sei le esposizioni lunghe. Non ci sono casi con il solo nucleo del compagno marcato DQ 256, né casi con DQ 2048 nei due nuclei. [Definizioni DQ ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions)

Questo controllo usa saturazione full-well osservata, senza troncamento digitale. Le coppie erano già risolte nelle pose corte. Le pose lunghe della stessa visita condividono il riferimento e gli altri picchi sono semplicemente non associati alle coppie selezionate. Restano aperti la completezza, il tasso di falsi sdoppiamenti, il recupero del flusso delle singole componenti e la prova nativa. Il risultato contribuisce a SATURATION_BLEND/2 senza chiudere l’asse.

Le due esecuzioni hanno prodotto JSON identici. Passare a verifica.py la radice dell’archivio coordinatore, questa directory e il percorso dei pacchetti Astropy e NumPy. I FITS e i dati di registrazione restano nei fascicoli di origine su H.