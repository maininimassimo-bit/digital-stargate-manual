# BKL-046 · Nuclei stellari rifiutati con le WCS d’archivio in Omega Centauri

Il campione usa 866 sorgenti Gaia FPR distinte, misurate in entrambe le pose lunghe su tessere tenute fuori dal fit astrometrico. Sono state selezionate con DQ d’archivio idonei in un nucleo di 3 × 3 pixel. La selezione non legge le maschere ricalcolate. Le coordinate sono fissate per il confronto con le WCS corrette.

| Chip | Stelle | Almeno un pixel del nucleo rifiutato in una delle due pose, bit 0 | Stesso conteggio con bit 256 |
| --- | ---: | ---: | ---: |
| 1 | 435 | 435 | 435 |
| 2 | 431 | 428 | 428 |
| Totale | 866 | 863 | 863 |

In entrambi i rami, il pixel centrale è rifiutato in 1.697 osservazioni su 1.732. I due rami possono differire nei pixel vicini mantenendo lo stesso verdetto sul centro. La valutazione riguarda un campione selezionato di stelle isolate e il confronto di due maschere. Non identifica autonomamente la natura fisica di ciascuna flag.

Il risultato con le WCS d’archivio è riproducibile. Il confronto con le WCS Gaia FPR resta in elaborazione. [Replay con WCS d’archivio](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ccd4a33d9499aed4d4a23bf22033825894fd0ff6)

