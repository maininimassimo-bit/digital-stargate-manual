# ASI2600MC · Varianza assoluta e soglia nominale sulle coppie di flat escluse

Il calcolo riproduce i 2.520 esiti sulle pose scure e applica lo stesso schema a sette coppie di flat reali da 3 s, su nove riquadri, quattro parità Bayer e cinque fasi bilineari. Ogni somma di quattro uscite usa un supporto nativo 3×3 disgiunto dagli altri supporti. Per ogni coppia esclusa si stima la varianza sulle altre sei coppie di flat oppure sulle sette coppie scure della stessa durata. La coppia di verifica conserva le ampiezze originali delle differenze divise per radice di due.

| Mezzo pixel sui due assi | Rapporto mediano varianza prevista/misurata | Somme oltre 1,96 sigma |
| --- | ---: | ---: |
| Altri flat, previsione diagonale | 0,436 | 49,50% |
| Altri flat, pesi condivisi | 0,982 | 31,95% |
| Altri flat, varianza empirica | 1,079 | 29,43% |
| Pose scure della stessa durata, pesi condivisi | 0,000281 | 98,09% |

Con la propagazione dei pesi condivisi stimata dagli altri flat, l'errore assoluto mediano della varianza è 7,42% e il P95 è 46,90%. Le percentuali di escursione per coppia vanno dal 6,80% all'89,91%. Una varianza mediana prossima a quella osservata nei riquadri convive con ampie differenze nella frequenza delle escursioni assolute. Il confronto riguarda differenze non centrate. Illuminazione residua, struttura spaziale e scarti fra pose possono contribuire alle escursioni.

Il banco comprende una sola durata e un solo livello illuminato. Le 1.260 combinazioni condividono le sette coppie originali. Restano aperti la copertura statistica, il guadagno elettronico, la linearità su dosi multiple e la risposta nativa. Nessuna prova QHY o PixInsight.

Per riprodurre usare verifica.py con il runtime NumPy/Astropy, la directory degli ZIP originali, il kit dei calibratori e una nuova directory di uscita. Due esecuzioni hanno prodotto rapporti e dettagli compressi identici. [Rapporto delle pose scure](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/a5c0ae3ae250b872bbe637ff3a7c9805d1fb254b/docs/project/bkl046-asi2600mc-rumore-coppie-escluse-20261207/riscontro.json)
