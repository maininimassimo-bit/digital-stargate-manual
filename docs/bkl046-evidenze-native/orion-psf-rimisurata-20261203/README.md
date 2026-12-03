# BKL-046 · PSF misurata dopo la convoluzione in Orion

Il test rilegge le stesse sei esposizioni della stima iniziale e riproduce le misure dei tre nuclei qualificati. Rimisura il nucleo con lo stesso modello circolare e il fondo planare dopo la convoluzione a FWHM nominale 3,8″ e 4,5″. I pixel della convoluzione richiedono almeno il 99% del peso su dati utilizzabili. Al centro si ripete la misura lasciando fuori, a turno, la stella usata per la calibrazione del kernel. In periferia è disponibile una sola stella e la prova riutilizza quella stella per calibrazione e misura.

| Regione e prova | FWHM nominale | Misure accettate | FWHM rimisurato |
| --- | ---: | ---: | ---: |
| Centro, stella esclusa dalla calibrazione | 3,8″ | 12 su 12 | 3,85–3,98″ |
| Centro, stella esclusa dalla calibrazione | 4,5″ | 12 su 12 | 4,58–4,73″ |
| Periferia [2,0], calibrazione sulla stessa stella | 3,8″ | 5 su 6 | 4,00–4,04″ |
| Periferia [2,0], calibrazione sulla stessa stella | 4,5″ | 4 su 6 | 4,73–4,80″ |

Tutti gli esiti accettati superano il valore nominale. Il massimo scarto osservato è 0,23″ al centro e 0,30″ in periferia. Le dodici misure centrali sono ripetizioni su due stelle e sei esposizioni. Il risultato controlla il nucleo e documenta la perdita di supporto a maggior sfocatura. Restano aperte le ali, la variabilità spaziale della PSF e la validazione fuori campione in periferia. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12. Passare l'archivio coordinatore BKL‑046 su H:, la directory con Astropy 7.2.0 e NumPy 2.3.5, la directory con SciPy 1.18.1, il volume delle analisi precedenti e un nuovo JSON d'uscita.

