# BKL-046 — Rumore nei grezzi ZTF contemporanei a M20

Le stesse quattro notti e i quadranti Q1 dei CCD 08, 12, 14 e 15 sono confrontati in 121 celle interne da 256 × 256 pixel per orientamento. Per ogni cella si stima la varianza equivalente gaussiana da MAD delle differenze fra coppie adiacenti disgiunte. Le differenze orizzontali sono sui grezzi e le differenze verticali dopo sottrazione della mediana dell’overscan per riga. L’overscan elettronico usa le 20 colonne centrali. Si conservano anche i controlli con l’intera striscia in orizzontale e con le righe centrate in verticale.

I file sono FITS Rice con dithering sottrattivo. Si legge il passo ZSCALE di ciascuna immagine e striscia e si sottrae la stima `ZSCALE²/12` alla rispettiva varianza misurata. La correzione approssima la quantizzazione e non ricostruisce i campioni prima della compressione.

## Risultato

- Rispetto all’8 e al 9 luglio, il 22 giugno ha un aumento mediano di varianza nei pixel illuminati, al netto della variazione stimata dall’overscan, di circa **48–73 DN²**. L’aumento stimato dall’overscan è circa **1,1–1,9 DN²**.
- L’eccesso di varianza è positivo in 121 celle su 121 per tutti i confronti con luglio, in entrambe le direzioni. Questi sono conteggi descrittivi su rivelatore e non prove statistiche indipendenti.
- Il rapporto mediano fra eccesso osservato e aumento previsto dalla statistica di Poisson con il guadagno nominale è **1,41–2,32** nei confronti con luglio. Il 19 giugno fornisce un confronto distinto, con rapporti **1,29–1,61** e variazioni di overscan prossime a zero.

Il controllo elettronico misurato e la quantizzazione non spiegano da soli il cambiamento. Il modello fotonico nominale da solo sottostima l’aumento. Le differenze includono potenziali effetti di struttura del cielo e sorgenti, e la prova non misura in modo indipendente il guadagno o altre componenti spaziali del rumore. È un confronto a coordinate di rivelatore fisse, senza maschera DQ o riallineamento celeste.

Due esecuzioni hanno prodotto gli stessi byte. Il report è evidenza offline per NOISE_FLUX e DIFFUSE_BACKGROUND. Nessun avvio PixInsight o chiusura scientifica.

- [Convenzione FITS per immagini compresse e dithering](https://fits.gsfc.nasa.gov/registry/tilecompression/tilecompression2.3.pdf#page=6)
- [Sorgenti e manifest congelato dei 16 FITS](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/f4a124a211d992a7078bd850801fddb92654f540/docs/project/bkl046-ztf-m20-simultaneous-raw-controls-20261207)
