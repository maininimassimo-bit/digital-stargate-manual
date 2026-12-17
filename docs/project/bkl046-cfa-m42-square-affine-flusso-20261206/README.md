# BKL-046 · Fotometria Square con trasformazione affine completa su M42

La prova rilegge 16 RAW e sei dark verificati. L'affine usa 20 stelle di calibrazione e viene applicato alle aperture di 24 stelle fuori fit. Il confronto usa gli stessi centri stimati, con o senza la parte lineare dell'affine. Mantiene identici i limiti di validità dei pixel nativi, apertura, anello di fondo e supporto comune alle quattro combinazioni di geometria e pixfrac. I pesi delle intersezioni sono espressi in area della griglia di riferimento.

| Banda | Stelle comparabili | Variazione mediana assoluta del contrasto pixfrac | Variazione massima assoluta | Inversioni di segno |
| --- | ---: | ---: | ---: | ---: |
| R | 24 | 0,078 punti percentuali | 0,489 punti percentuali | 2 |
| G | 24 | 0,053 punti percentuali | 0,161 punti percentuali | 2 |
| B | 24 | 0,044 punti percentuali | 0,398 punti percentuali | 0 |

Il contrasto è il rapporto di flusso fra pixfrac 0,7 e 1,0 espresso in percentuale. Il più grande cambiamento di flusso a pixfrac fisso fra affine completo e centri soltanto è 0,471% nel rosso a 0,7. Le 48 verifiche con l'identità sul RAW di riferimento riproducono il cammino separabile. A parità di stelle, il cammino con soli centri riproduce i precedenti contrasti entro 0,00095 punti percentuali con il nuovo supporto comune. Due esecuzioni hanno impronte identiche.

Il risultato riguarda aperture locali, questa camera e questa coorte. La misura del flusso assoluto indipendente e il riscontro del processo nativo restano aperti.
