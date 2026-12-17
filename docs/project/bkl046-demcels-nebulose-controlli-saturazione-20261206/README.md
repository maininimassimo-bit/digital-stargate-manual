# BKL-046 — controlli di saturazione N662 su tre nebulose

Le aperture di SMP16, SMP34 e SMP71 sono state individuate dalla WCS sulle singole pose DeMCELS candidate. Il confronto usa immagine e maschera InstCal della stessa versione, controllate per numero di esposizione e CCD. Il campione comprende 34 misure da 26 esposizioni distinte. Otto esposizioni compaiono su due sorgenti e restano identificabili nel rapporto. [Metodo di verifica del CCD](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/c680b8a411a245ed4d9d9d14ea5a22c7a615bd0e)

| Sorgente | Pose da 30 s con saturazione o bleeding entro 1″ | Pose da 800 s con saturazione o bleeding entro 1″ | Pixel centrale saturo nelle pose da 800 s |
|---|---:|---:|---:|
| SMP16 | 0/7 | 1/11 | 0/11 |
| SMP34 | 0/3 | 0/5 | 0/5 |
| SMP71 | 0/3 | 4/5 | 2/5 |

Il controllo distingue sorgenti con comportamento diverso alla stessa durata. Per SMP16, un rivelatore vicino al bordo è stato recuperato verificando i centri dei pixel di ciascuna apertura circolare, dopo che la richiesta iniziale di un riquadro di 37 × 37 pixel aveva ecceduto il bordo. In quella posa non si rilevano i valori DQ 3 o 4 nelle aperture complete. Per una posa SMP71 nessun CCD della maschera completa contiene la coordinata e cinque candidati degli archivi non hanno la coppia della stessa versione nel risultato SIA. [Definizione dei flag DQ, tabella 4-6](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf#page=97)

La prova riguarda le pose individuali identificate. Le liste di ingressi e pesi dei mosaici non sono state determinate. I FITS completi delle maschere, i rivelatori scientifici e le risposte d'archivio sono custoditi su H:. Il riepilogo è fissato da SHA-256 fbd1cf1337100a71ff1c921f6e41af0b757eb81b227e36aa3abb5600a8260c6b.
