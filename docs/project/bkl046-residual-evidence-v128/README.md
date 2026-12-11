# BKL-046 · Finestre fisse e salti del picco in 47 Tucanae

La prova riprende le 424 coppie escluse dal fit astrometrico delle pose F606W da 35 e 350 secondi. I centroidi sono calcolati in finestre 5×5 e 7×7 centrate sulla proiezione Gaia arrotondata ai pixel. La finestra è fissata prima di leggere i valori SCI. Il rapporto conserva i rifiuti DQ ed ERR e confronta il centro precedente solo sulle stesse coppie ammesse dalla nuova misura.

| Chip | Finestra | Coppie | Oltre 0,25 px, precedente → fisso | P90 dello spostamento, precedente → fisso |
|---|---|---:|---:|---:|
| UVIS1 | 5×5 | 229 | 21 → 1 | 0,074 → 0,088 px |
| UVIS2 | 5×5 | 194 | 12 → 2 | 0,061 → 0,161 px |
| UVIS1 | 7×7 | 224 | 20 → 2 | 0,072 → 0,059 px |
| UVIS2 | 7×7 | 191 | 12 → 3 | 0,061 → 0,062 px |

Le finestre fisse riducono i grandi salti e cambiano la distribuzione degli scarti. La finestra 5×5 peggiora il P90 su entrambi i chip. L'accordo con Gaia migliora nei riepiloghi, ma l'uso di Gaia per fissare la finestra può spostare la misura verso il riferimento. Le pose condividono il puntamento. Resta da verificare il trasferimento tra pixel diversi e da quantificare la distorsione del centratore; il confronto non stabilisce la fase assoluta.

Le richieste MAST per la ricerca posizionale sono scadute senza un catalogo utilizzabile. La documentazione STScI identifica GO-11444 come sorgente di pose UVIS F606W di 47 Tucanae con più offset. [Documentazione STScI sulla distorsione WFC3](https://hst-docs.stsci.edu/wfc3ihb/appendix-b-geometric-distortion/b-1-overview)

Il replay produce gli stessi byte. Zero prove PixInsight e zero chiusure scientifiche.
