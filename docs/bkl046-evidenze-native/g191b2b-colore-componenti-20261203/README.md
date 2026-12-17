# BKL-046 · Scarti per banda nei rapporti ACS G191B2B

Il replay usa le due coppie di fondo e i due spettri CALSPEC già congelati per le sei pose del programma 10054. Calcola gli scarti firmati delle medie di flusso per banda e per singola esposizione. Verifica che lo scarto del rapporto sia la differenza degli scarti fra numeratore e denominatore divisa per uno più lo scarto del denominatore.

| Selezione | Numeratore rispetto a CALSPEC | F660N rispetto a CALSPEC | Rapporto rispetto a CALSPEC |
| --- | ---: | ---: | ---: |
| F606W con DQ256 conservato | −0,34% a −0,13% | −1,25% a −1,06% | +0,87% a +0,99% |
| F606W con DQ256 escluso | −14,44% a −14,24% | −1,25% a −1,06% | −13,40% a −13,28% |
| F658N senza saturazione | −0,54% a −0,21% | −1,25% a −1,06% | +0,71% a +0,86% |

F660N spiega il segno positivo del rapporto quando il pixel F606W viene conservato, anche se entrambi i flussi medi restano sotto CALSPEC. Il rapporto F658N/F660N senza saturazione presenta uno scarto positivo di ordine simile. La verifica riguarda una stella di calibrazione e usa curve ACS statiche e correzioni tabulate. Resta aperto il confronto indipendente e non c'è una nuova esecuzione nativa.

Per riprodurre, passare a verifica.py l'archivio BKL046-ACS-G191B2B-colore-CALSPEC-v1.zip e un nuovo percorso JSON. Due esecuzioni hanno prodotto un rapporto identico. [Confronto F606W](../g191b2b-calspec-flusso-20261203/README.md)
