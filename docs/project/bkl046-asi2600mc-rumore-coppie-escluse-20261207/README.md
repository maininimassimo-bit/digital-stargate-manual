# BKL-046 · Varianza assoluta con coppie ASI2600MC escluse

Le sette coppie cronologiche di dark da 180 s e di pose scure da 3 s sono valutate escludendo di volta in volta l’intera coppia dalla stima della varianza. Le differenze sono divise per radice di due. Ogni somma di quattro uscite bilineari usa un supporto nativo 3×3 disgiunto dagli altri supporti. La prova non centra e non riscala le misure escluse. Il rapporto conserva 2.520 combinazioni di coppia, riquadro, parità Bayer e fase.

| Serie a mezzo pixel sui due assi | Escursioni oltre 1,96 sigma con diagonale | Con propagazione dei pesi condivisi | Varianza empirica dalle altre coppie |
| --- | ---: | ---: | ---: |
| Dark 180 s | 12,66% | 4,41% | 4,25% |
| Pose scure 3 s | 12,79% | 4,54% | 4,49% |

Con propagazione dei pesi condivisi, l’errore mediano della varianza è 11,30% sui dark e 9,88% sulle pose brevi. Il P95 resta 39,28% e 30,29%. Le percentuali di escursione sono descrittive. I riquadri e le fasi riusano le stesse acquisizioni e il test copre una sola sessione, senza illuminazione e con ricampionamento offline. NOISE_FLUX/3 resta aperto.

Eseguire `verifica.py` con runtime NumPy/Astropy, directory dei due ZIP FITS, directory del kit `BKL046-ASI2600MC-covarianza-calibratori-v1`, `protocollo.json` e nuova directory di uscita. Le due repliche hanno prodotto rapporti e dettagli compressi identici.