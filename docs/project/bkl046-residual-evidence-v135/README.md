# BKL-046 · Copertura astrometrica su due visite di Omega Centauri

La prova trasferisce il protocollo di 47 Tucanae a due pose pubbliche F606W di Omega Centauri. La posa da 35 s appartiene a GO-11452; quella da 40 s a GO-11911. Le visite distano circa 183,45 giorni e gli angoli PA_V3 differiscono di circa 178,16° modulo 360. Il cono Gaia DR3 contiene 10.592 sorgenti. Le quattro coppie di chip mantengono le stesse soglie per qualità Gaia, isolamento, DQ, ERR e segnale. Il criterio di qualità è applicato prima della misura dei pixel.

| Chip 35 s → chip 40 s | Riferimenti Gaia di verifica in sovrapposizione | Coppie ammesse |
|---|---:|---:|
| UVIS1 → UVIS1 | 134 | 0 |
| UVIS1 → UVIS2 | 333 | 0 |
| UVIS2 → UVIS1 | 360 | 0 |
| UVIS2 → UVIS2 | 0 | 0 |

Nei quattro piani SCI si contano 3.832 rifiuti per qualità astrometrica, di cui 3.071 con codice Gaia 3. Si tratta di occorrenze nei piani, con sorgenti che possono ricorrere tra pose. Tutti i 166 rifiuti DQ/ERR della finestra 7×7 presentano il bit 256 nella combinazione dei flag. Per UVIS il bit indica saturazione a pieno pozzo. Nessuna cella fornisce ancore comuni utilizzabili dai tre metodi. [Definizione dei flag DQ UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

I numeri descrivono la copertura disponibile con queste due pose e queste soglie. La rotazione da sola non rende valutabile il trasferimento. I rapporti mantengono tutti gli esiti e non producono percentili quando il campione è vuoto. Resta da qualificare una coppia non satura su un altro campo o con pose più brevi e un riferimento esterno controllato. Il replay produce gli stessi byte. Zero prove PixInsight e zero chiusure scientifiche.
