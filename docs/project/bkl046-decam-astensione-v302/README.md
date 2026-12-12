# BKL-046 — Verifica dell'astensione con aperture vicine

Misurando il ritaglio originale nella stessa posizione dell'iniezione, a 1.500 unità il P90 dell'errore residuo dopo sottrazione del contributo locale scende sotto lo 0,50% per entrambi i campi e profili gaussiani. La misura usa i pixel che per una stella reale sarebbero occupati dalla stella. Serve a scomporre l'errore dell'iniezione.

Nel test predittivo quei pixel sono esclusi. La regola usa solo la mediana delle tre altre aperture vicine e accetta se il contributo stimato è entro il 5% del flusso noto iniettato.

| A 1.500 unità, per ciascun profilo | M83 | NGC 1365 |
| --- | ---: | ---: |
| Iniezioni accettate dalla regola | 2 | 12 |
| Accettate con errore effettivo oltre il 5% | 2 | 12 |
| Rifiutate | 46 | 32 |
| Indisponibili | 0 | 4 |

A 10.000 unità, con FWHM 3 px, tutte le 48 accettazioni in M83 e tutte le 44 in NGC 1365 rispettano il limite per le posizioni provate. La regola fallisce nel regime debole e non è qualificata per la produzione. Il controllo esclude un solo offset alla volta e usa il flusso noto dell'iniezione. La replica è identica byte per byte.
