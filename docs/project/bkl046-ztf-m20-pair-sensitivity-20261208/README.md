# M20 ? Sensibilita del confronto PS1 e della ripetibilita ZTF

Il test mantiene 29 coppie di stelle e 287 confronti con il catalogo PS1, oltre a 142 misure di ripetibilita in cinque blocchi di visite ZTF. Per ogni coppia calcola la mediana dello scarto assoluto con una sorgente e quella con due sorgenti, poi ne riporta la differenza. Valori positivi favoriscono il modello a due sorgenti. I numeri non coincidono con la differenza delle mediane aggregate dei due modelli, perche il calcolo qui conserva l'appaiamento.

| Separazione | Vantaggio mediano rispetto a PS1 | Vantaggio di ripetibilita | Coppie che migliorano in entrambi |
| --- | ---: | ---: | ---: |
| 2-3 secondi d'arco | +0,3973 mag | -0,0143 mag | 3/7 |
| 3-4,5 secondi d'arco | +0,0372 mag | +0,0049 mag | 4/7 |
| 4,5-6 secondi d'arco | +0,1587 mag | +0,0007 mag | 7/15 |

Il vantaggio rispetto a PS1 ha segno positivo in tutte le fasce anche omettendo una coppia di stelle, omettendo uno dei cinque blocchi di osservazioni o traslando la calibrazione di 0,05 mag in entrambi i sensi. Sotto 3 secondi d'arco la ripetibilita rimane peggiore dopo ogni omissione di una singola coppia di stelle. Omettendo singoli blocchi di visite il suo segno cambia, con valori da -0,0323 a +0,0140 mag. Per le tre fasce il segno della ripetibilita puo cambiare con la scelta del blocco di visite.

Il risultato quantifica la sensibilita del campione M20, senza stimare intervalli di confidenza o accuratezza assoluta. Le osservazioni condividono lo stesso campo. Il codice, eseguito due volte con gli stessi rapporti d'ingresso, ha prodotto gli stessi byte. Il comando usa Python con verifica.py, rapporto del contrasto PS1, rapporto delle coppie osservate e un nuovo output.
