# BKL-046 · Saturazione delle sorgenti usate per la PSF di N11B

Sono stati acquisiti e verificati per SHA-256 i 18 FLC MAST indicati negli otto mosaici HLA del programma HST 9419. Il contesto HLA identifica i contributi effettivi al centro delle sorgenti. I 54 contributi centrali coincidono con l'estensione del rivelatore prevista dalle posizioni Gaia propagate all'epoca di ogni esposizione. In 50 contributi il picco supera la soglia conservativa. Tutte le 24 combinazioni sorgente–mosaico hanno almeno un contributo con picco verificato.

| Sorgente Gaia DR3 | Combinazioni con DQ 256 nel raggio di 3 pixel |
|---|---|
| 4662155977262805504 | F550M e F814W, in entrambe le visite |
| 4662155977262804480 | F814W, visita 02 |
| 4662155977299073920 | Nessuna delle otto combinazioni |

Sono stati osservati sette contributi centrali con pixel DQ 256, ripartiti in cinque combinazioni sorgente–mosaico. Nessun DQ 2048 compare entro sette pixel negli intorni dei contributi verificati. F658N e F660N sono privi dei due flag nei campioni esaminati. I due oggetti con flag DQ 256 vanno esclusi dove il nucleo è saturo prima di usare le larghezze per stimare un kernel empirico. [Definizione ufficiale dei flag ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions).

I mosaici HLA archivistici derivano da CALACS 8.3.4 e 8.3.5. I FLC scaricati da MAST sono ricalibrati con CALACS 10.4.1. L'identità delle esposizioni e i chip contribuenti sono verificati. Il riscontro non ricostruisce le maschere DQ originali dei singoli FLC del 2016, né qualifica la PSF empirica. [Struttura dei prodotti ACS](https://hst-docs.stsci.edu/acsdhb/chapter-2-acs-data-structure/2-2-acs-file-structure) · [Contesto dei mosaici HLA](https://hla.stsci.edu/hla_faq.html).

Riproduzione in ordine con acquisisci.py, verifica-contesto.py, verifica.py e sintesi.py. L'archivio H: contiene i 3.031.885.440 byte dei FLC e i riscontri. La copia su O: contiene codice, manifest e risultati.