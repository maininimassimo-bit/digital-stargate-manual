# BKL-046 — Sensibilità della maschera ausiliaria per il fondo di IC 1805

La posa da misurare mantiene il profilo iniettato a 2 ADU. Nelle due differenze ausiliarie, che usano pose distinte da quelle della misura, cresce solo il picco digitale da 2 a 128 ADU. Il rumore osservato, la forma del profilo, le coppie e il metodo di mascheratura restano invariati. Il livello iniziale riproduce tutte le 504 prove v153. I livelli aggiuntivi sono un controllo esplorativo su sette forme già esaminate nel medesimo campo. [Protocollo v153](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/216b1ebc0ec6df295f0f4bb8e6736e1b643f07e7/docs/project/bkl046-residual-evidence-v153)

| Picco ausiliario, ADU | Con almeno una cella contaminata esclusa | Con supporto sufficiente | Piano entro 5%, maschera ricalcolata | Piano entro 5%, maschera fissata dopo l'iniezione |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 0 | 504 | 0 | 0 |
| 4 | 147 | 503 | 9 | 0 |
| 8 | 337 | 432 | 20 | 23 |
| 16 | 361 | 432 | 16 | 97 |
| 32 | 430 | 432 | 16 | 144 |
| 64 | 432 | 432 | 16 | 144 |
| 128 | 432 | 432 | 16 | 144 |

Ciascuna riga ha 504 prove. A 128 ADU il profilo largo centrale resta senza esclusioni in tutte e 72 le prove. Il filamento corto centrale esclude tutte le celle contaminate in tutte e 72 le prove e passa con il piano a maschera fissata. Con la maschera ricalcolata, nessuna delle 72 passa. Per il filamento vicino al bordo sinistro, 72 prove perdono il supporto minimo richiesto in almeno una partizione. Il rapporto conserva perdite, astensioni e risultati anche con il modello a offset.

L'aumento del segnale ausiliario permette di distinguere il limite di rilevazione dal limite di supporto e dall'effetto del cambio della maschera. Questa scala digitale non qualifica strumenti o esposizioni reali. Restano aperti il trasferimento con una fonte ottica indipendente e il collaudo nativo. Il replay usa i dati e le librerie fissati in v153, con il protocollo v154 e una nuova destinazione per il rapporto.
