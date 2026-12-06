# SMP31, verifica sulle ali osservate nelle pose lunghe N662

Il test usa le 17 coppie ammissibili fissate dalla calibrazione Gaia delle esposizioni individuali, con almeno una coppia per ciascuna delle otto pose da 800 s. Prima e dopo l'allargamento gaussiano si confrontano gli stessi pixel della posa lunga con DQ pari a zero e supporto completo del modello. La scala relativa e la covarianza sono fissate dalla calibrazione stellare. La trasformazione usa le WCS native e proiezione bilineare. Il fondo viene stimato separatamente nella corona 5–7 arcsec di ciascuna immagine. Nelle ali della nebulosa non si adattano scala, fondo o traslazione.

| Corona (arcsec) | Errore L2 relativo mediano, senza allargamento | Con allargamento | Coppie migliorate |
| --- | ---: | ---: | ---: |
| 1,5–2,5 | 30,17% | 20,04% | 16/17 |
| 2,5–3,5 | 30,47% | 19,77% | 17/17 |
| 1,5–3,5 | 30,53% | 21,24% | 16/17 |

L'errore è la norma L2 dei residui divisa per quella dei valori osservati sugli stessi pixel. Nella corona 1,5–3,5 arcsec il flusso predetto rimane mediamente più basso in termini di mediana del bias integrato (−12,65%, estremi −38,21% e +11,29%). Il modello migliora il confronto sulle ali osservate, ma conserva un errore rilevante e non convalida il riempimento del nucleo saturo. La differenza fra la scala fotometrica in apertura finita e quella applicabile a tutta la PSF, gli scarti astrometrici residui e la struttura del fondo sono possibili fattori da misurare. Le coppie condividono esposizioni e non costituiscono 17 repliche indipendenti. Nessuna chiusura scientifica è attribuita.
