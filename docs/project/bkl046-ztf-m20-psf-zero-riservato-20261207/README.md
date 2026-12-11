# M20 ZTF · Larghezza della PSF e zero fra notti stimati su stelle distinte

Si riproducono le cinque coppie e le quattro partizioni spaziali del confronto precedente. L'offset fra notti è la differenza mediana di magnitudine sulle 15 stelle di stima. Le 15 stelle riservate non concorrono a stimare la larghezza o l'offset. Il confronto usa lo stesso insieme di stelle in ogni metodo.

| Modello | Con zero originale | Con offset comune della gaussiana del log | Con il proprio offset |
| --- | ---: | ---: | ---: |
| PSF empirica | 9/20 | 4/20 | 3/20 |
| Gaussiana con fattore fisso di Orione | 9/20 | 12/20 | 13/20 |
| Gaussiana con fattore locale | 6/20 | 4/20 | 8/20 |

La tabella conta le combinazioni coppia e partizione in cui lo scarto assoluto mediano delle stelle riservate è minore di quello della gaussiana con larghezza del log, sotto lo stesso schema di offset. Confrontando ciascun modello con sé stesso, la correzione con il proprio offset migliora lo scarto in 18/20 per la larghezza del log e il fattore di Orione, in 17/20 per il fattore locale e in 9/20 per la PSF empirica. Il P90 rimane distinto e il rapporto conserva i singoli esiti. Le combinazioni condividono stelle e visite e non quantificano la probabilità di trasferimento.

Due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre, passare a zero.py gli argomenti di larghezza-m20.py e aggiungere la cartella di quello studio. Restano aperti la verifica della calibrazione assoluta e il confronto PixInsight nativo.
