# BKL-046 · ZTF M20, comparabilità tra coppie lunari e controlli

Il campione completo contiene 21 coppie lunari e sette controlli. Per verificare la comparabilità, l'algoritmo abbina coppie lunari e controlli dello stesso anno con sei variabili: cambi di seeing, massa d'aria e punto zero, seeing e massa d'aria medi, ed epoca media. Usa ciascuna coppia al massimo una volta, massimizza il numero di abbinamenti e poi minimizza la distanza quadratica. Intensità e rumore entrano nel calcolo solo dopo l'assegnazione. Le soglie sono scelte per questa diagnostica retrospettiva. [Protocollo](protocollo.json)

| Tolleranze | Abbinamenti | Contrasto mediano d'intensità (DN) | Contrasto mediano di rumore robusto (DN²) | Contrasto mediano dei secondi momenti corretti (DN²) |
| --- | ---: | ---: | ---: | ---: |
| Strette | 1 | +679,02 | +36,71 | +47,64 |
| Doppie | 5 | +679,02 | +5,05 | +11,96 |
| Solo stesso anno | 5 | +492,68 | +36,71 | +2,04 |

Il solo abbinamento con tolleranze strette è del 2024. Con tolleranze doppie si ottengono un abbinamento nel 2023, tre nel 2024 e uno nel 2025. Tutti e cinque hanno contrasto d'intensità positivo. Tre su cinque hanno contrasto positivo per ciascuna delle due misure di rumore. Con il solo vincolo dell'anno cambiano gli abbinamenti e le mediane di rumore. Il confronto d'intensità resta positivo nei sottoinsiemi disponibili. La copertura stretta è troppo piccola per isolare un effetto lunare, e i risultati del rumore dipendono anche dall'abbinamento. [Riscontro](riscontro.json) · [Campione completo](../bkl046-ztf-m20-complete-frozen-cohort-20261208/README.md)

Le due esecuzioni hanno prodotto lo stesso file, poi riprodotto dall'archivio. L'archivio contiene i quattro ingressi con impronte fissate. Eseguire misura.py con la directory estratta e un percorso d'uscita nuovo. Nessuna prova nativa o chiusura scientifica.