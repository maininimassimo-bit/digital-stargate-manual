# NGC 288 con maschera DQ d’archivio

Lo studio integra il [confronto FLT/FLC](NGC288-FLC-FLT.md) di BKL‑046 su due esposizioni ACS/WFC F606W da 10 s. Il campione precedente partiva da 24 coppie sorgente-esposizione con il flag 4096 al centro. Qui è stato selezionato un picco per ciascuna regione di 512 × 512 pixel sui soli FLT MAST, prima di misurare gli FLC corrispondenti. L’analisi usa le posizioni sul rivelatore, le mappe di area dei pixel e la maschera DQ d’archivio con i soli valori 0 e 64 ammessi.

| Esposizione | Picchi | Misure con entrambi gli anelli al raggio di 12 px | Scarto massimo FLT/FLC |
|---|---:|---:|---:|
| `j9l9abyoq` | 64 | 52 | 2,401% |
| `j9l9ada9q` | 64 | 49 | 2,626% |

Tutte le 101 misure del raggio primario rientrano nella soglia del 5%. Lo scarto è calcolato sul flusso netto di coppie con copertura comune. I 27 picchi rimanenti restano nel denominatore e non hanno una misura valida con entrambi gli anelli.

Il WCS MAST originale e il WCS con rifinitura affine concordano su 126 associazioni Gaia univoche per esposizione, corrispondenti a 111 sorgenti distinte. La rifinitura ha escluso dagli ancoraggi le posizioni Gaia entro 8 pixel dai picchi esaminati. I quattro gruppi di ancoraggi esclusi dalla stima hanno residui P90 fra 0,361 e 0,406 pixel. Nessuno dei 512 controlli con posizioni traslate di 20 pixel ha dato una corrispondenza concordante. L’intersezione tra le associazioni e la misura fotometrica primaria comprende 100 coppie sorgente-esposizione e 90 sorgenti distinte.

La selezione da FLT favorisce picchi puliti e luminosi. Le misure riguardano il confronto relativo fra prodotti d’archivio della stessa esposizione. La validazione del flusso assoluto, il confronto con la calibrazione CALACS in corso e la prova scientifica con PixInsight restano aperti.

[Riscontro e impronte delle evidenze](NGC288-supporto-DQ-Gaia-riscontro.json)
