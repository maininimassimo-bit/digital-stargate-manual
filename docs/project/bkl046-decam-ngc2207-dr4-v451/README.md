# BKL-046 — Sensibilità alle bande SkyMapper DR4 su NGC2207

Sugli stessi 303 spettri Gaia XP qualificati, il confronto v450 è stato replicato esattamente. Le bande SkyMapper storiche sono state poi sostituite dalle risposte g e r digitalizzate dalla figura 1 del preprint degli autori. L'immagine originale del sorgente arXiv è identificata da SHA-256. La procedura ricostruisce il bordo superiore delle aree colorate, usa la scala degli assi per convertire le coordinate e integra la curva come risposta fotonica. Le colonne con meno di cinque pixel del colore atteso sono raccordate allo zero ai margini. La figura è una fonte grafica, quindi le code a basso throughput e le zone coperte da altre curve hanno risoluzione limitata. [Preprint e sorgente](https://arxiv.org/abs/2402.02015) · [Pubblicazione DR4](https://doi.org/10.1017/pasa.2024.53)

| Banda | Scarto medio totale (mag) | Differenza sintetica tra bande (mag) | Intervallo con perturbazioni della traccia (mag) | Residuo nel sistema SkyMapper (mag) |
| --- | ---: | ---: | ---: | ---: |
| g | +0,17951 | +0,16254 | +0,15492 a +0,17018 | +0,01697 |
| r | −0,05990 | −0,07452 | −0,07846 a −0,07064 | +0,01462 |
| g−r | +0,23941 | +0,23706 | +0,23225 a +0,24195 | +0,00235 |

Gli intervalli derivano dalle quattro perturbazioni di ±2 pixel orizzontali e verticali più la traccia centrale. Rappresentano sensibilità alla lettura della figura, senza coprire l'incertezza fisica delle bande o la calibrazione del catalogo. Con queste risposte, la differenza di banda continua a spiegare gran parte dello scarto medio su NGC2207. La calibrazione SkyMapper DR4 usa Gaia XP per il punto zero, quindi il confronto con Gaia XP condivide parte della calibrazione. La validazione assoluta e il riscontro su campi indipendenti restano aperti. Il rapporto raccoglie anche i risultati per CCD e per la seconda risposta DECam. La replica ha la stessa impronta del rapporto.

