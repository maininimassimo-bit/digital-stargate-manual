# BKL-046 · NGC 6341 · Due riferimenti brevi per candidati con saturazione A/D

La coorte da posa corta comprende 319 nuclei con bit 2048 nella posa ACS F606W da 90 s. Le esposizioni da 5 s e 0,5079 s sono distinte e appartengono alla stessa visita. Per registrare la posa subsecondo si usano solo le tessere pari della posa da 5 s. Le tessere dispari forniscono i candidati. Si richiedono impronta univoca, centroide valido nella posa subsecondo, nucleo senza flag in entrambe le pose corte e fit ePSF valido. I risultati si stratificano per presenza del bit 4096 nella posa lunga.

| Nucleo nella posa da 90 s | Coppie brevi valide / candidate | Entro il 5% | Entro il 10% | Mediana dello scarto firmato | P90 assoluto |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2048 senza 4096 | 123/126 | 84 | 118 | −3,60% | 7,67% |
| 2048 con 4096 | 184/193 | 141 | 182 | −3,68% | 6,08% |

Lo scarto è il rapporto tra il flusso per secondo nella posa da 0,5079 s e quello nella posa da 5 s, meno uno. Le due categorie presentano uno scarto mediano simile. La prova non identifica se derivi da tempo effettivo, campionamento, modello PSF o altri effetti. Per scegliere un riferimento serve confrontarlo con controlli integri a luminosità e posizione comparabili. I valori nella posa da 90 s non sono entrati nella misura breve del flusso. Il recupero dei nuclei saturi e il flusso assoluto restano aperti.

Riproduzione con verifica.py, passando prima lo script del fit mascherato, quindi lo script e il rapporto congelati della coorte da posa corta, compare_epsf.py, il FITS ePSF pre-SM4, gli stessi sei ingressi della verifica della coorte e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Due esecuzioni hanno prodotto byte identici. Nessuna prova PixInsight e nessuna chiusura scientifica. [Coorte da posa corta](../ngc6341-coorte-posa-corta-20261203/README.md)
