# Recupero di una risposta originale nel piano F06

La simulazione usa la lista congelata da 336 pose e i tempi sintetici del banco. Per ciascuna delle due sessioni, con e senza indicatore del primo blocco, sono state valutate le 276 coppie di risposte mancanti in tre modelli, per 3.312 confronti. Tutti gli otto contrasti tornano stimabili recuperando la risposta originale di uno dei blocchi mancanti, anche nei due casi critici di doppia esclusione.

| Modello | Peggior fattore di varianza finito con due risposte mancanti | Peggior fattore dopo il miglior recupero singolo | Peggior fattore recuperando una risposta qualsiasi |
| --- | ---: | ---: | ---: |
| Senza termini temporali | 15,40 | 2,94 | 3,62 |
| Termine quadratico interno al blocco | 30,68 | 3,13 | 4,07 |
| Tre termini temporali | 23.172.977,37 | 22,18 | 167,85 |

I fattori sono relativi allo stesso modello con tutte le risposte; i massimi sono arrotondati per eccesso. La scelta del blocco da recuperare dipende dal modello. Il calcolo presuppone che dai file della stessa acquisizione si possa ricostruire la risposta identica, con i suoi tempi e la provenienza originale. Una nuova acquisizione richiede una valutazione distinta. Nessuna modifica alla lista congelata e nessuna qualifica scientifica o di produzione.

Eseguire recupero.py con la radice dei dossier F06 e il percorso di un nuovo JSON. Due esecuzioni hanno prodotto SHA-256 56541dfa4b3c58a10da7ce81bce89cb311af1fbd89f7dfbf2172542326f30802.
