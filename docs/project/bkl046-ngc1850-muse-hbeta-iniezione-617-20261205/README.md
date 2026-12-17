# Sensibilità del residuo stretto MUSE Hβ della sorgente 617

Il verificatore riproduce esattamente i 1.008 adattamenti alla sorgente 617 delle visite del 15 gennaio 2019 e del 6 febbraio 2021. Aggiunge poi agli stessi profili normalizzati una componente gaussiana di area nota e ripete l'adattamento delle ali e del nucleo. Le prove usano gli stessi tre centri e tre FWHM del piano di analisi. Per ciascuna iniezione il conteggio usa il modello al centro e alla larghezza corrispondenti, con e senza una costante locale.

| Area equivalente iniettata (Å) | Residui positivi su 1.008 |
|---:|---:|
| 0 | 0 |
| 0,125 | 4 |
| 0,25 | 59 |
| 0,50 | 717 |
| 0,75 | 987 |
| 1,00 | 1.008 |
| 1,50 | 1.008 |
| 2,00 | 1.008 |

Con 1 Å iniettato, la variazione del residuo rispetto alla prova senza iniezione è circa 0,87–1,02 Å. Il punto in cui gli adattamenti cambiano segno dipende dalla combinazione di profilo, larghezza e livello del residuo originale. Le prove riusano gli stessi dati e non sono osservazioni indipendenti. Questo è un test di risposta sui profili, senza nuova realizzazione di rumore, iniezione nei cubi, calibrazione a flusso di riga o stima del livello di confidenza. Il dato delimita l'interpretazione dei residui negativi e non stabilisce un limite fisico di emissione o variabilità.

Eseguire inietta.py con Python 3.12 e NumPy 2.3.5. Passare nell'ordine la cartella della [sottrazione empirica](../bkl046-ngc1850-muse-hbeta-residuo-stretto-20261205), il riscontro dei [profili](../bkl046-ngc1850-muse-hbeta-profili-617-20261205), il riscontro della [separazione dei vicini](../bkl046-ngc1850-muse-hbeta-separazione-hst-20261205) e il percorso di un nuovo JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 d5924e58e8bef3b2ff5be6da4e2220bd03a0a1be4091a9bec980c832865a7112.
