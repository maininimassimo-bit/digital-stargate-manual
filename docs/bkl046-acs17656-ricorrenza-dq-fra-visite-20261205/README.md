# BKL-046 · Ricorrenza del bit DQ 4096 su ACS 17656

Il controllo usa sei immagini F606W di NGC 104, divise in due visite rispettivamente di due e quattro pose. Confronta le coordinate del rivelatore nei due chip. Sono state verificate le dimensioni, le trasformazioni lineari LTM e LTV, e le impronte dei FITS. Due esecuzioni hanno restituito lo stesso rapporto.

| Chip ACS | Coordinate con 4096 in entrambe le visite | Di cui senza 8192 in alcuna occorrenza di 4096 |
| --- | ---: | ---: |
| 1 | 9.370 | 6.466 |
| 2 | 7.348 | 4.770 |

Le sei immagini sono entrate nel confronto senza modifiche e condividono il riferimento DARKFILE. Il riscontro documenta la ricorrenza fra visite in un campo diverso da NGC 288. Per misurare l'associazione con pixel caldi indipendenti servono dark disgiunti dal riferimento del prodotto per la configurazione e l'epoca di queste pose. Nessuna prova PixInsight è stata eseguita.

Il rapporto riporta gli hash degli ingressi, la geometria e gli istogrammi. Il verificatore riceve, nell'ordine, la directory Python con NumPy e Astropy, la directory dei sei FITS e il percorso di un nuovo rapporto.
