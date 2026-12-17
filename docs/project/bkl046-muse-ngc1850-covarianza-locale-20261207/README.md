# BKL-046 · Covarianza locale su aperture riservate NGC 1850

La stima locale usa il sottoinsieme geometrico opposto nello stesso ritaglio e l’altra finestra spettrale. Le 426 valutazioni del confronto fra campi sono state riprodotte e confrontate sulle stesse aperture. Le due repliche sono identiche.

| Apertura | Mediana e P90, covarianza locale | Mediana e P90, covarianza da 30 Doradus |
| --- | ---: | ---: |
| 1×1 | 9,6% e 22,8% | 8,1% e 25,4% |
| 3×3 | 11,9% e 28,0% | 34,0% e 64,7% |
| 5×5 | 9,6% e 30,1% | 66,0% e 116,5% |

Nel 5×5 il modello locale raggiunge la soglia mediana in ognuno dei tre prodotti, ma il P90 resta sopra il 25% in tutti e tre. Nel 1×1, dove i termini fuori diagonale non contribuiscono, due prodotti su tre raggiungono entrambe le soglie. Il controllo lascia aperto NOISE_FLUX/3. I residui di continuo possono includere struttura astrofisica o cielo e il modello locale condivide il ritaglio con la verifica.

Per riprodurre, eseguire `verifica.py` con runtime NumPy/Astropy, directory dei ritagli NGC 1850, directory dell’esperimento precedente `d39a4afeedd4c073d132c8856334dc063224af9f`, `protocollo.json` e nuovo rapporto.