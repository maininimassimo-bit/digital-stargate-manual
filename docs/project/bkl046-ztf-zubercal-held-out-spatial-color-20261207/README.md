# BKL-046 — Trasferimento dei residui spaziali a notti e settori ZTF riservati

Il campione contiene 362 stelle Orion e 1968 stelle M20 con colore PS1 valido e settore coerente in tutte e quattro le notti. Il rapporto precedente viene riprodotto byte per byte prima di usare i suoi abbinamenti. Si confrontano una previsione spazialmente costante, un modello con colore e magnitudine PS1 e lo stesso modello con posizione X e Y nel ritaglio del rivelatore. La previsione usa solo le tre notti rimanenti. Nella verifica più restrittiva, anche tutte le stelle del settore di test vengono escluse dalla stima. I settori richiedono almeno 15 stelle comuni.

Il punteggio valuta la forma centrata del residuo e rimuove il livello mediano della notte di verifica a tutti i modelli. Questa misura non stima lo zero point assoluto di una nuova posa. Si calcola separatamente il residuo ZTF con colore rispetto a PS1, quello Zubercal rispetto a PS1 e la differenza diretta Zubercal meno ZTF.

| Campo | Esclusione | Differenza Zubercal−ZTF, P90 mediano con residuo costante, mmag | Colore e magnitudine | Anche X e Y |
| --- | --- | ---: | ---: | ---: |
| Orion | Notte | 17,60 | 21,72 | 20,92 |
| Orion | Notte e settore | 16,20 | 19,80 | 19,49 |
| M20 | Notte | 16,95 | 17,77 | 17,36 |
| M20 | Notte e settore | 17,45 | 18,33 | 19,07 |

Per la differenza tra calibrazioni, nessuno dei due modelli supera il riferimento costante sul P90 mediano di queste quattro prove. Per il residuo assoluto Zubercal rispetto a PS1, nella sola prova combinata notte e settore, X e Y riducono lievemente il P90 mediano rispetto al riferimento costante, da 30,72 a 29,98 mmag in Orion e da 72,52 a 71,48 in M20. I risultati dei singoli settori variano. Le griglie riusano le stesse osservazioni e l'archivio e Zubercal condividono segnale e calibrazione di riferimento. Il risultato riguarda i modelli lineari messi alla prova e il campione ammesso. Restano aperti la verifica di strutture non lineari, il recupero del file starflat e la prova nativa.

Per riprodurre da DSG-Shared, eseguire misura.py con la radice della prova PS1 e il percorso di uscita. Le fonti sono vincolate per SHA-256. Due esecuzioni hanno prodotto gli stessi byte. [Rapporto di calibrazione con colore PS1](../bkl046-ztf-zubercal-ps1-color-control-20261207/riscontro.json)
