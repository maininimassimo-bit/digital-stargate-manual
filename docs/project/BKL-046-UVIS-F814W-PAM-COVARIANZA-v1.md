# BKL-046 · UVIS F814W, correzione di area e ricampionamento

Negli otto FLC di NGC 3510 e NGC 4565, la correzione STScI è applicata a SCI e ERR per CCD fisico prima dell'interpolazione e della propagazione della covarianza. Le mappe di 4.096 × 2.051 pixel si allineano a entrambi i chip con binning unitario e offset nulli. Il confronto verifica le coordinate, il supporto e i motivi di esclusione rispetto ai rapporti precedenti. Le calibrazioni degli intervalli restano congelate. [Mappe ufficiali UVIS](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/pixel-area-maps)

Per NGC 2808 i conteggi delle aperture coperte restano uguali prima e dopo la correzione in tutte le 12 condizioni di visita e raggio. La variazione relativa massima della semiampiezza mediana è 0,287%. A 5 pixel il massimo è 0,156%. Le due coppie di visite e le aperture rappresentano ancora due campi esterni. Altre geometrie e grandi spostamenti di puntamento richiedono un controllo separato.

L'operatore resta quello delle aperture compensate e il risultato misura la sensibilità alla correzione di area. La qualifica del flusso di una sorgente richiede correzione d'apertura, incertezze sistematiche, soglia scientifica e prova nativa. NOISE_FLUX/3 resta aperto. I risultati si riproducono byte per byte. Zero esecuzioni native e zero chiusure scientifiche. [Fotometria UVIS STScI](https://hst-docs.stsci.edu/wfc3dhb/chapter-9-wfc3-data-analysis/9-1-photometry)

| Artefatto | SHA-256 |
| --- | --- |
| Fascicolo su H | 1b08e723364d7b7589f28e02e3185462daeddb027811fcc220bcdca3b80da137 |
| Riepilogo | bedf63398fb08a5b06f0d6259efc4ba379ddcd638233ae6c0a4e26292b4a3642 |
| Protocollo | 66556dc11b33c83117de17556742c234c762af27de2381b6726f61395e5e9c21 |
