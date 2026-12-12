# BKL-046 · NGC 1850 · separazione dei picchi adiacenti v690

La prova misura quanto i picchi distinti attorno alla sorgente Gaia DR3 4661271076597871488 spieghino la variazione relativa di F673N/F656N tra visite. Le posizioni del bersaglio provengono dalla registrazione MUSE–Gaia. I centri adiacenti sono misurati sul continuo MUSE 5100–5300 Å, così da includere picchi senza identificazione Gaia verificata.

Sono ammessi picchi locali fra 1,2″ e 2,85″ dal bersaglio con intensità superiore al 2,5% del suo massimo e corrispondenza entro 0,32″ nelle tre visite. Tre picchi soddisfano i criteri. Due sono fra 1,94″ e 2,55″ dal centro e il più luminoso è a circa 2,6–2,7″. Le intensità riportate nel JSON sono altezze nel continuo e non flussi integrati.

| Visita rispetto al 2021-02-06 | Solo bersaglio, fondo locale | Bersaglio e tre picchi, stesso fondo | Variazione dovuta al fit congiunto |
| --- | ---: | ---: | ---: |
| 2019-01-14 | −8,51% … −5,87% | −8,41% … −5,78% | −0,03 … +0,12 punti percentuali |
| 2020-11-21 | −7,00% … −3,90% | −6,92% … −4,06% | −0,16 … +0,08 punti percentuali |

Il confronto varia soltanto la presenza dei tre profili aggiuntivi, a parità di pixel, FWHM del bersaglio e fondo in ciascuna coppia di fit. Si usano due raggi, tre modelli cromatici e le stesse correzioni mediane dei cinque controlli v688. Le sorgenti vicine adottano la FWHM del bersaglio nella stessa banda. Sono verificati copertura delle risposte ≥99,5%, flussi positivi e condizionamento geometrico. Le differenze rispetto a v688 includono anche il maggiore raggio del fit di fondo.

Nei sei modelli la sottrazione dei picchi risolti cambia il risultato di al massimo 0,16 punti percentuali. Restano aperti contributi sotto la risoluzione, profili non circolari, risposta cromatica locale e variabilità della sorgente. Nessuna chiusura scientifica BKL-046.

## Riproduzione

Passare a separa-vicine.py la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. Lo script verifica le impronte delle evidenze v686–v688 e dei cubi conservati su H:. Due esecuzioni hanno prodotto lo stesso JSON.
