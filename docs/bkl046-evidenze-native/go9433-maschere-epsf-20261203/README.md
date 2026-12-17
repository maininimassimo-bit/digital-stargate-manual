# BKL-046 · NGC 104 · Trasferimento della fotometria ePSF mascherata

Il controllo usa due coppie ACS/WFC F606W da 10 s e 340 s del programma GO-9433. Riproduce il registro v758 prima di stimare il flusso. Per visita usa le posizioni riservate alla verifica della registrazione e richiede il nucleo integro nella posa corta. Riusa la PSF pre-SM4, il fit e i controlli di validità di NGC 6341. I campioni con bit DQ 4096 e altri bit nel nucleo sono esclusi dalla misura di recupero.

| Visita | Misure con solo bit 4096 | Entro il 5% | Entro il 10% | P90 dello scarto assoluto |
| --- | ---: | ---: | ---: | ---: |
| 01 | 15/15 | 12 | 15 | 6,52% |
| 95 | 21/21 | 14 | 20 | 8,66% |

Per visita ci sono 484 controlli integri confrontabili. Si trasferisce la maschera del medesimo chip con fase subpixel più vicina. Il P90 dello scarto fra pose prima e dopo l'applicazione della maschera passa da 5,68% a 6,08% nella visita 01 e da 5,57% a 5,79% nella visita 95. Il P90 della sola variazione di ampiezza indotta dalla maschera è rispettivamente 2,79% e 3,83%.

Nessun candidato con il flag è stato misurato come tale in entrambe le visite. I confronti misurano quindi la ripetibilità fra esposizioni della stessa visita. Restano aperti la verifica del flusso assoluto, i nuclei saturi e il collaudo PixInsight. Nessuna chiusura scientifica.

Per riprodurre, passare a verifica.py gli ingressi flux.py e flux-ledger.json v758, verifica.py della fotometria mascherata NGC 6341, compare_epsf.py, il FITS ePSF pre-SM4, la directory FITS v756, short-matches.json v757, le dipendenze Python, una directory temporanea e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Due esecuzioni hanno prodotto rapporti byte per byte identici. [Controllo NGC 6341](../ngc6341-flusso-mascherato-20261203/README.md)
