# BKL-046 · 30 Dor, prima della combinazione del cubo A826

I quattro cubi delle singole esposizioni sono quelli indicati da DCARC1–DCARC4 nell'header di A826. I rispettivi PROV1, ARCFILE e ORIGFILE confermano l'associazione ai quattro grezzi. Sono stati richiesti ritagli con la stessa banda dei confronti precedenti. Una seconda acquisizione ha riprodotto i campioni DATA e STAT e le coordinate usate, preservando la prima copia su H. [ESO, accesso ai cubi delle singole esposizioni](https://www.eso.org/sci/observing/phase3/data_releases/IDP_MUSE_IFU_release_description_1.1.pdf#page=25)

La misura usa gli stessi 25 punti celesti, il canale a 6568,74 Å e le stesse finestre di continuo. I quattro log scipost confermano l'applicazione della correzione baricentrica. Si contano solo spaxel distinti, con DATA finito e STAT finito e positivo in tutte le finestre richieste.

| Ora del grezzo (UTC) | Avviso di probabile saturazione IFU 24 | Sotto il continuo nel canale, spaxel validi |
| --- | --- | ---: |
| 09:10:05.503 | Assente dal log | 17/17 |
| 09:21:26.136 | Presente | 19/20 |
| 09:32:45.366 | Presente | 5/5 |
| 09:44:05.439 | Presente | Campione senza spaxel validi |
| Prodotto combinato A826 | Tre ingressi segnalati | 25/25 |

Quattro traslazioni diagnostiche di 0,08″ lasciano 17/17 sotto il continuo nella prima esposizione. Nella seconda il conteggio varia fra 17/20 e 19/20. Nella terza il supporto varia fra 5 e 10 spaxel, tutti sotto il continuo. La depressione è quindi già osservabile prima della combinazione, anche nell'esposizione priva dell'avviso. Restano da attribuire i singoli spaxel ai pixel del rivelatore e da distinguere gli effetti di saturazione, calibrazione e riduzione. [Avvisi ESO nei tre prodotti](../bkl046-30dor-a826-origine-e-archivio-20261204/README.md)

I quattro grezzi, i quattro ritagli dei cubi singoli e le tabelle CalSelector sono conservati su H con le impronte delle acquisizioni. Le repliche delle misure coincidono. Nessun nuovo avvio PixInsight e nessuna chiusura scientifica.

## Riscontro sui grezzi

I quattro originali sono stati riletti integralmente per SHA-256. Le matrici sono individuate dal nome di estensione, indipendentemente dal loro ordine nel FITS. In CHAN24 sono presenti 5.490 pixel al massimo digitale di 65.535 nella prima esposizione senza avviso e 45.791, 44.893 e 39.623 nelle tre successive. Per CHAN23, usato come controllo adiacente, i conteggi sono rispettivamente 3.078, 3.358, 3.724 e 6.938. Il massimo digitale e i conteggi dell'avviso sono misure distinte. Una sola soglia numerica sul frame grezzo non riproduce i tre conteggi della pipeline. Le quattro tabelle CalSelector hanno 23 righe ciascuna e restano disponibili per risalire alle calibrazioni. [Ricostruzione delle tabelle di pixel MUSE](https://www.eso.org/observing/dfo/quality/MUSE/pipeline/pipe_reduc.html)
