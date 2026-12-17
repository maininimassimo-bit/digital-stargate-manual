# BKL-046 | Riscontro spettroscopico esterno per Gaia XP 418/612

LAMOST DR12 v2.0 restituisce tre spettri a bassa risoluzione per ciascuna sorgente. Gli identificativi Gaia coincidono con quelli della coorte congelata. Le due sorgenti furono osservate entrambe il 12 gennaio 2012 e il 3 febbraio 2012. le due osservazioni ulteriori risalgono a date diverse. Gli originali FITS gzip sono conservati su H con SHA-256 nel manifest. Il cono SDSS DR18 di 10″ e il riquadro di ricerca più ampio sulle coordinate medie delle fibre DESI DR1 non restituiscono righe per i due centri. [LAMOST DR12 v2.0](https://lamost.org/dr12/v2.0/doc/lr-data-production-description) · [DESI DR1 presso NOIRLab](https://datalab.noirlab.edu/data/desi)

L’integrazione usa FLUX e IVAR in COADD con lunghezze d’onda in vuoto. Usa il supporto comune alle due sorgenti, IVAR positiva, entrambe le maschere a zero e flusso finito. I due criteri operativi sono almeno il 95% del peso AB della banda e segnale/rumore integrato diagonale almeno 10 per ciascuna sorgente. Il segnale/rumore diagonale è un indicatore di selezione e trascura correlazioni e sistematiche. LAMOST fornisce una calibrazione relativa del flusso.

| Abbinamento | Peso comune J0378 | Esito |
| --- | ---: | --- |
| 12 gennaio 2012 | 13,14% | copertura insufficiente |
| 3 febbraio 2012 | 13,77% | copertura insufficiente |
| 11 gennaio 2016 e 10 maggio 2013 | 98,45% | S/N J0378 di 6,74 per la sorgente 612 |
| Altri sei abbinamenti | 13,14–13,77% | copertura insufficiente |

J0395 ha supporto completo nei nove abbinamenti. L’unico abbinamento con buona copertura anche in J0378 dà un colore differenziale diagnostico di +0,182 mag, su date diverse e con S/N insufficiente in J0378. Nessun abbinamento supera entrambi i criteri sul colore blu. Il controllo g−r passa i criteri numerici per tutti i nove incroci e dà −0,011 e −0,097 mag nelle due osservazioni della stessa notte, a fronte di −0,141 mag da J-PLUS. Gli incroci riusano gli spettri e la differenza nei controlli suggerisce cautela sulla stabilità fotometrica. La discriminazione fra integrazione XP firmata e azzerata resta priva di una conferma spettroscopica indipendente qualificata. Nessun criterio di chiusura è promosso.

Replay con `cerca-spettri.py <directory> replay` e `integra-lamost.py <directory> <cartella-curve-JPLUS> <runtime-Astropy>`. I file FITS possono essere recuperati dagli URL nel manifest.
