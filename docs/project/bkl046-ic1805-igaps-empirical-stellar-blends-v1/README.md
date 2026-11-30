# IC 1805 — Coppie stellari sovrapposte con profili empirici IGAPS

Per SATURATION_BLEND/2, PSF_PIXEL/4 e FILTER_COLOR/3 ho costruito sovrapposizioni con profili H-alfa e r misurati in quattro visite. Ho scelto 177 coppie di stelle distinte all'interno di ciascuna visita, con identità Gaia escluse dalla stima dei profili. Ho combinato separazioni, direzioni, rapporti di flusso e colori fissati. Il fit ha a disposizione le posizioni nominali e stima due flussi e un fondo costante per banda. I 17.523 casi per metodo riusano i profili e non sono misure indipendenti. [PSF ellittica a monte](../bkl046-ic1805-igaps-elliptical-psf-transfer-v1/README.md)

Entro tre pixel, rispettano congiuntamente la tolleranza del 5% su entrambi i flussi e colori 1.540 casi su 7.965 con i profili nativi per banda, 982 con il profilo condiviso prima dell'adeguamento, 2.225 con il kernel circolare locale e 2.224 con quello ellittico locale. A otto pixel i rispettivi casi entro soglia sono 1.253, 934, 1.869 e 1.930 su 3.186. L'ellitticità aggiunge poco per le coppie più vicine in questa prova.

Entro tre pixel, trasferire insieme profilo e kernel ellittico da un altro puntamento lascia 185 casi entro soglia. Mantenere i profili locali e trasferire solo il kernel porta il conteggio a 1.376. Entrambi restano sotto i risultati dei kernel locali. Il riepilogo contiene gli errori per visita e l'impronta del rapporto caso per caso, conservato nelle due copie di archivio.

I profili empirici ereditano il rumore e la sottrazione del fondo delle pose originali. La sovrapposizione non aggiunge saturazione, rumore fotonico specifico o ricerca delle posizioni. Restano da verificare le sovrapposizioni osservate con flussi indipendenti, la risposta a sorgenti estese mescolate con sorgenti puntiformi e la riproduzione nativa. Nessuna chiusura scientifica.

Il [confronto su coppie osservate](coppie-osservate.md) riporta i controlli Gaia, Pan-STARRS e CFHT.
