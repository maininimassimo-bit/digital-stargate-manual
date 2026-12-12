# BKL-046 · La modifica DQ di NGC 288 messa alla prova su ACS 17656

Il confronto rilegge due pose F606W da 150 s di una stella con una scia satura di 11 pixel e le due pose brevi da 40 s. Usa FITS, centri, aperture, PAM, fondo comune e soglia del 97% fissati in precedenza. Varia i bit DQ soltanto nell’apertura della posa lunga e soltanto in memoria. Riporta ogni esito, compresi quelli senza supporto sufficiente.

| Bit rimossi nella posa lunga | Apertura primaria jfdp02vfq | Apertura di replica jfdp02vdq |
| --- | ---: | ---: |
| Nessuno | 316/317 | 303/317 |
| 4096 | 316/317 | 303/317 |
| 8192 | 316/317 | 309/317 |
| 4096 e 8192 | 316/317 | 316/317 |

La replica perde 14 pixel con la maschera originale. Sette combinano 4096 e 8192, sei hanno soltanto 8192 e uno ha il bit 16. Nessuno dei 14 appartiene alla scia. Rimuovere soltanto 4096 lascia quindi invariato il supporto sotto soglia, mentre nei dati NGC 288 la stessa modifica dell’apertura recupera dieci casi. Forzando la rimozione di 8192, lo scarto della replica è compreso fra +2,80% e +3,64% rispetto alle due pose brevi. Rimuovendo entrambi i bit, lo scarto è compreso fra +3,21% e +4,05%.

Il risultato mostra che la procedura di recupero è sensibile alla sovrapposizione dei flag nel dominio osservato. I risultati dopo il cambio del bit 8192 sono controfattuali. La validità dei pixel rimossi e la prestazione della routine PixInsight restano da verificare. Due letture hanno prodotto lo stesso rapporto.

Per ripetere, passare a verifica.py le directory NumPy/Astropy e SciPy, il dossier ACS 17656 con i FITS e le PAM, il dossier di sensibilità, il rapporto JSON NGC 288 per zona e un nuovo output. [Controllo NGC 288 per zona](../bkl046-ngc288-dq4096-per-zona-20261204/README.md)
