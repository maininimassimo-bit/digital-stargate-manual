# Esclusioni di risposta nei contrasti F06 a 336 pose

Per ciascuna sessione e per i modelli con e senza indicatore del primo blocco, il controllo valuta tutte le 24 esclusioni singole e le 276 doppie. Mantiene l'ordine eseguito dei blocchi. Confronta il modello congelato con la variante contenente i tre termini di tempo del banco sintetico.

| Modello | Casi con almeno un contrasto perso, una esclusione | Casi con almeno un contrasto perso, due esclusioni | Peggior fattore di varianza finita, una esclusione | Peggior fattore di varianza finita, due esclusioni |
| --- | ---: | ---: | ---: | ---: |
| Congelato | 0 su 96 | 2 su 1104 | 3,62× | 15,40× |
| Con tre termini di tempo | 0 su 96 | 2 su 1104 | 167,85× | 23,17 milioni × |

I fattori si riferiscono allo stesso modello completo prima delle esclusioni. Nella variante con il tempo, il caso peggiore cade nella seconda sessione con l'indicatore del primo blocco e riguarda il contrasto switch/short/D1. Due contrasti non sono stimabili in ciascuno dei due casi segnalati. L'aritmetica è razionale. I casi estremi e quelli con perdita di stimabilità sono stati verificati con un fit diretto.

Il risultato distingue la stimabilità dalla precisione. La variante con i termini di tempo rimane un controllo di sensibilità. Non è stato modificato il piano congelato e nessuna acquisizione fisica è stata eseguita.

Passare a esclusioni.py la radice dei dossier F06 e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256 05058520f071c1af1ffbec70da728fb147e955e9ebe423e6baa0ad16839cc67b.
