# BKL-046 — Struttura ripetibile nelle coppie ACS GO-9433

Per ciascuna visita 01 e 95 si confrontano due pose ripetute da 340 s in F606W. Si usano le finestre predefinite dalla posa breve, una maschera comune a ciascuna coppia e la differenza ai medesimi pixel del rivelatore. La differenza è normalizzata con ERR sommati in quadratura. Il confronto non usa ricampionamento. Lo spostamento WCS mediano è 0,008–0,031 pixel nelle finestre utilizzate.

| Misura | Intervallo delle mediane |
| --- | ---: |
| Rapporto di varianza 2 × 2 nelle singole pose | 1,318–2,074 |
| Rapporto di varianza 2 × 2 delle differenze | 0,969–1,002 |
| Rapporto di varianza 2 × 2 del controllo indipendente | 0,980–1,003 |
| Correlazione incrociata dei residui delle pose | 0,231–0,487 |
| Dispersione robusta della differenza normalizzata per ERR | 0,979–1,010 |

Le mediane riguardano entrambi i CCD e due soglie di clipping. Restano 31 o 32 finestre per combinazione. Il rapporto 2 × 2 divide la varianza della somma di quattro residui per la somma delle loro varianze marginali. Nelle differenze gran parte della correlazione a corto raggio osservata nelle singole immagini non si ripresenta. La correlazione incrociata è compatibile con struttura condivisa. Questo controllo non separa il segnale astronomico da struttura strumentale condivisa e non valida il modello ERR vicino a sorgenti sature o sovrapposte.

Due esecuzioni hanno prodotto rapporti completi identici su H:. SHA-256 `264108289f0db1f226f29b7a1a9dfe6017607931d3ec683d92bead7c0731ef57`. Nessun avvio PixInsight o chiusura scientifica.
