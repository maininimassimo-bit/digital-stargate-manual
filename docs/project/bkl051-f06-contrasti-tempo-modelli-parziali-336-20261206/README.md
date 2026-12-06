# Aggiustamenti temporali parziali F06 con risposte mancanti

Per ciascuna sessione e per i modelli con e senza indicatore del primo blocco, il controllo valuta tutte le 24 esclusioni singole e le 276 doppie sugli stessi blocchi connessi. I fattori confrontano la varianza con quella del medesimo modello senza esclusioni. I tempi sono quelli del banco sintetico.

| Modello | Massimo con una esclusione | Massimo con due esclusioni | Massima proiezione residua non modellata con due esclusioni |
| --- | ---: | ---: | ---: |
| Termine lineare nel tempo trascorso | 55,05× | 378,73× | 35,51% |
| Lineare e quadratico nel tempo trascorso | 44,31× | 1.529,85× | 68,36% |
| Termine quadratico interno al blocco | 4,07× | 30,68× | 14,22% |
| Tutti e tre i termini | 167,85× | 23,17 milioni × | 0% per le tre forme incluse |

Tutti gli aggiustamenti parziali perdono almeno un contrasto nei medesimi due casi di doppia esclusione con indicatore del primo blocco, uno per sessione. L'aggiustamento interno al blocco riduce il peggior aumento di varianza fra le alternative aggiustate, ma lascia passare parte della deriva nel tempo trascorso. I casi estremi e quelli con perdita di stimabilità sono verificati con un fit diretto.

Il rapporto circoscrive il compromesso tra protezione dalla deriva e precisione nel banco sintetico. La lista congelata resta invariata. Restano da verificare i tempi osservati e la forma della deriva con camera e monitor fisici.

Passare a modelli.py la radice dei dossier F06 e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256 8c127e8718fbede4a8a4513d581addbb23ea81d0c8430da3efd710746712459b.
