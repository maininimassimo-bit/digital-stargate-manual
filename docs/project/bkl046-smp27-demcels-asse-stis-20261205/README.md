# SMP27 · Misura DeMCELS lungo l'asse trasversale STIS

DISPAXIS = 1 identifica l'asse della dispersione. L'asse trasversale STIS ha ORIENTAT = 173,612° da nord verso est nelle due integrazioni e nel prodotto combinato. Il WCS dell'immagine 50CCD della stessa visita restituisce 173,61252° per l'asse Y. Si ripete la misura DeMCELS lungo queste direzioni e con PA_APER = 173,57590° come verifica di sensibilità. [Definizione degli assi STIS](https://hst-docs.stsci.edu/stisdhb/chapter-2-stis-data-structure/2-6-stis-coordinate-systems)

Il prodotto a continuo sottratto misura 1,152–1,154″ in T16 e 0,913″ in T05. Il profilo trasversale STIS misura 0,381–0,410″. I tre angoli danno scarti inferiori a 0,001″ entro ciascuna stima del fondo. La misura allinea la direzione celeste. Il profilo STIS è una proiezione della regione spettrale e il profilo DeMCELS viene campionato attraverso il nucleo. Restano aperte la risposta degli strumenti, la separazione fra morfologia e PSF e l'indipendenza delle tessere.

Il verificatore legge i FITS e i rapporti vincolati per SHA-256. Due esecuzioni hanno prodotto rapporti byte per byte identici.
