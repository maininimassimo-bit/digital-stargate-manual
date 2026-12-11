# BKL-046 · Cause dei rifiuti alle aperture nel programma WFC3 12333

Ho riletto i 59 FITS esclusi per supporto delle aperture dopo la centratura fra bande. Ho riprodotto le somme archiviate e separato i pixel esclusi nel disco da 5 pixel da quelli compresi fra 5 e 10 pixel. Centri, PAM, mediana del fondo e controlli DQ restano quelli del censimento. [Censimento 12333](../bkl046-wfc3-grw70-12333-screening-v1/README.md) · [Protocollo](protocollo.json)

Per 42 pose il flusso a 5 pixel è già presente nel rapporto originale. Le altre 17 non hanno supporto valido al raggio minore. Tutte le 59 pose hanno almeno un pixel non valido entro 10 pixel. Il bit dei pixel caldi si trova nel disco interno di 10 pose e nell’anello esterno di 39. I conteggi possono sovrapporsi. Le regioni esaminate non contengono flag di saturazione. [Riscontro](riscontro.json)

Fra i 36 gruppi confrontabili, undici hanno flussi validi nelle tre bande a 5 pixel, su otto visite fisiche. Otto gruppi sono su UVIS1 e tre su UVIS2. Il conteggio a un solo raggio descrive un possibile campione diagnostico e conserva il requisito originale di entrambe le aperture per il trasferimento. FILTER_COLOR/2 resta aperto.

