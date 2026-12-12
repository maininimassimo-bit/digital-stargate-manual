# BKL-046 · SMP31 · Effetti separati di scala e registrazione

Il controllo usa il nucleo osservato nella posa da 590,7106 s,
sei pose da 30 s e otto maschere DQ3/4 proiettate da pose lunghe.
Ricalcola tutte le quattro combinazioni tra scala stellare
da 2,5″ o 3,5″ e correzione astrometrica stellare assente o presente.
Si usa lo stesso insieme di esposizioni nelle quattro combinazioni.
Le 1.152 misure integrate e assolute già disponibili per le due
combinazioni diagonali sono riprodotte entro 1e-12.

A PSF comune e raggio di misura 2,5″:

| Scala stellare | Correzione | Entro ±5% integrato | Residuo assoluto ≤5% |
| --- | --- | ---: | ---: |
| 2,5″ | Assente | 27/48 | 0/48 |
| 2,5″ | Presente | 22/48 | 11/48 |
| 3,5″ | Assente | 0/48 | 0/48 |
| 3,5″ | Presente | 0/48 | 0/48 |

Con la scala da 2,5″ e la correzione, gli 11 casi con residuo assoluto
entro soglia soddisfano anche la soglia del flusso integrato.
Passare alla scala da 3,5″ aumenta lo scarto integrato in tutte
le 48 combinazioni, con variazione mediana di +3,50 punti percentuali
senza correzione e +3,49 con correzione. A scala 2,5″, la correzione
astrometrica riduce il residuo assoluto in 43/48 casi (mediana
−0,59 punti percentuali), con effetto mediano sullo scarto
integrato di +0,003 punti percentuali.

Il riscontro isola l'effetto delle due scelte già presenti
nell'analisi. Le 48 combinazioni condividono la stessa posa con
verità osservata. Il risultato non qualifica una scelta generale
della scala, l'incertezza statistica o la trasferibilità alla
ricostruzione delle pose realmente sature.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
af71d046d36ef1665a6a29ce0a53771229d8d1dd42f0394069b736d65fff8af9.
