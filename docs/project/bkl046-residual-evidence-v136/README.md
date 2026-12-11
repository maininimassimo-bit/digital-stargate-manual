# BKL-046 · Pose brevi F606W non sature in Omega Centauri

Dal catalogo HST ho fissato le prime due pose da 1 s e la prima da 350 s del programma 17262. I tre FLC sono normali, a puntamento fisso e alla stessa orientazione, nella stessa visita. Il controllo conserva la separazione per ID Gaia, l'isolamento e tutte le soglie della prova precedente. [Archivio HST MAST](https://archive.stsci.edu/missions-and-data/hst)

| Confronto | Chip | Gaia di verifica in sovrapposizione | Coppie misurate dai tre metodi |
|---|---|---:|---:|
| 1 s → 1 s | UVIS1 → UVIS1 | 496 | 1 |
| 1 s → 1 s | UVIS2 → UVIS2 | 502 | 4 |
| 1 s → 350 s | UVIS1 → UVIS1 | 495 | 0 |
| 1 s → 350 s | UVIS2 → UVIS2 | 502 | 0 |

Le quattro combinazioni fra chip diversi non mostrano sorgenti in sovrapposizione. Nessuna cella raggiunge il minimo di 20 coppie. Le pose brevi mantengono 3 ancore su UVIS1 e 1 su UVIS2 per posa; la lunga non ne mantiene alcuna. Le pose brevi hanno 138 rifiuti DQ/ERR per finestre 7×7, di cui 20 contengono il bit 256 di saturazione a pieno pozzo e 116 il bit 16 dei pixel caldi. Gli 80 rifiuti della posa lunga contengono tutti il bit 256. I bit possono coesistere. [Definizione STScI dei flag UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

La riduzione della saturazione migliora la copertura per queste pose senza rendere valutabile il trasferimento. Il risultato è limitato a GO-17262 e conserva tutti i veti. La replica è identica byte per byte; i tre FITS sono inclusi nel pacchetto verificato. Zero chiusure scientifiche e zero prove PixInsight.
