# BKL-046 | Ripetizione delle sorgenti nei confronti WFC3

Il confronto usa le stesse stelle di verifica e i criteri di astensione gia fissati. Le differenze sono finestra 7x7 meno finestra 5x5, in pixel della posa di riferimento. Sono conservate tutte le 56 celle, comprese le astensioni e quelle senza coppie sufficienti. Il protocollo include anche il confronto con il centroide al picco e la frequenza di scarti oltre 0,25 pixel.

| Campagna e strato | Occorrenze | ID Gaia | Scarto medio, un peso per sorgente |
| --- | ---: | ---: | ---: |
| 47 Tuc, accettate | 722 | 411 | -0,063 px |
| LMC 2009, accettate | 1.327 | 398 | -0,052 px |
| 47 Tuc, astensioni valutabili | 26 | 26 | +0,409 px |
| LMC 2009, astensioni valutabili | 22 | 22 | -0,002 px |
| LMC 2009-2026, astensioni valutabili | 20 | 20 | +0,102 px |

Il vantaggio medio della 7x7 nelle celle accettate mantiene il segno dando un solo peso a ogni ID e omettendo una posa di destinazione alla volta. Il ricampionamento per ID e condizionato alle pose e alla WCS condivise. Nei due strati sfavorevoli con una sola posa valutabile il controllo per omissione non e definito. Questi risultati misurano ripetibilita sul supporto esistente e conservano i casi contrari. Rimangono aperte l'accuratezza assoluta e l'incertezza tra campi e visite indipendenti.

La riproduzione si esegue con Python 3.12, misura.py, un percorso di uscita nuovo e la cartella sources inclusa nel fascicolo. Nessuna esecuzione PixInsight.
