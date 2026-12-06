# BKL-046 · Sensibilità direzionale del fondo dei controlli SMP31 sul CCD N6

Il calcolo ripete la fotometria delle due pose DeMCELS alla PSF gaussiana comune. Sullo stesso anello di fondo di 5–7″ usa quattro semianelli orientati a est, ovest, nord e sud in coordinate celesti. Le aperture stellari mantengono lo stesso supporto. Per ciascuna direzione la scala fotometrica viene stimata sulle stesse stelle di calibrazione. La procedura riproduce il risultato di riferimento con l’anello intero.

| Apertura | Campione luminoso | Anello intero | Est | Ovest | Nord | Sud |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2,5″ | 23 sorgenti | −3,79% | −3,20% | −3,15% | −1,73% | −3,77% |
| 3,5″ | 21 sorgenti | −5,96% | −6,46% | −4,78% | −4,16% | −6,44% |

I valori sono mediane degli scarti in flusso. La differenza fra il massimo e il minimo delle quattro stime per sorgente ha mediana 1,60 punti percentuali a 2,5″ e 2,40 a 3,5″. Tutte le sorgenti luminose utilizzabili hanno uno scarto negativo in ciascun semianello. Vale anche per il sottoinsieme di nove sorgenti con filtro Gaia.

I semianelli adiacenti si sovrappongono e le stime riusano la stessa coppia di pose. La misura descrive la sensibilità del fondo a raggio fissato. Il precedente controllo a raggi diversi ha osservato un cambiamento più ampio e un’inversione di segno per alcune sorgenti. Restano da qualificare la stima fisica del fondo e la linearità del rivelatore.

Le due esecuzioni hanno prodotto lo stesso SHA-256, `e9b48e1ac950f37d386dc186153e63a3740344e816e9d08b821dccaeea7faac5`.
