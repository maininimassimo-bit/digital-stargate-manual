# BKL-051 F06 · Sensibilità al cambio di durata tra blocchi

Rilettura delle 240 righe della candidata controbilanciata. Per i 16 blocchi connessi di ogni sessione, il nuovo termine vale uno quando la durata dell'ultimo fotogramma del blocco precedente differisce dalla durata della posa preliminare del blocco corrente. Il primo blocco di ogni sessione ha indicatore zero e non ha un predecessore osservato. I blocchi di riconnessione sono fuori da questo modello.

| Sessione | Cambi prima dei blocchi | Peggior fattore di varianza aggiungendo il cambio | Gradi di libertà residui aggiungendo anche l'interazione di ordine |
| --- | ---: | ---: | ---: |
| 1 | 8 | 4,50× | 0 |
| 2 | 7 | 3,41× | 0 |

Il confronto è con il modello di ordine additivo usato sullo stesso roster. I fattori presuppongono errori indipendenti e di uguale varianza a livello di blocco. Considerando soltanto il termine di cambio, resta un grado di libertà per sessione. Con entrambi i termini i contrasti restano stimabili, ma il disegno per sessione è saturo e non dà una stima interna del rumore. Per stimare il rumore con quel modello servono osservazioni indipendenti aggiuntive o una stima esterna qualificata. Il termine è un'ipotesi di sensibilità, senza misura fisica di trascinamento.

Due esecuzioni hanno prodotto rapporti byte-identici. Il roster candidato e il piano congelato restano distinti. Nessuna acquisizione o ammissione richiesta. [Roster candidato](../bkl046-evidenze-native-20261201/bkl051-f06-roster-candidato-controbilanciato-20261205/riscontro.json)
