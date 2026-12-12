# BKL-046 MARS · Criteri del piano Orion e M20 per revisione

La scheda `criteri.json` vincola sei fonti e fissa le evidenze richieste per ogni esito. Su Orion si deve misurare la variazione di fondo per scala, fase e settore, separarla dal guadagno stellare e verificare la registrazione sui pixel. Su M20 serve un rifiuto nativo esplicito, attribuibile alla copertura dell'atlante, con due snapshot distinti e immutati. Un errore generico, una diagnosi assente o una verifica offline di geometria da sola lasciano il controllo inconclusivo. Un modello valido o un trattamento pubblicato richiedono di conservare un esito inatteso.

| Prestazione su iniezioni note | Orion | M20 |
| --- | ---: | ---: |
| Peggiore errore P95 di registrazione, pixel | 0,00537 | 0,00777 |
| Peggiore errore P95 di guadagno, punti percentuali | 0,138 | 0,318 |
| Minimo recupero dell'escursione a periodo 64 px, griglia singola | 3,71% | 3,71% |
| Minimo recupero a 64 px, quattro fasi | 72,10% | 72,10% |
| Minimo recupero a 128 px, quattro fasi | 93,40% | 93,40% |
| Minimo recupero a 512 px, quattro fasi | 99,25% | 99,25% |

Le cifre quantificano la sensibilità sul dominio iniettato e accompagnano la revisione delle tolleranze native, ancora aperta. I riquadri sfalsati si sovrappongono. I relativi conteggi non danno una numerosità indipendente per gli errori. Le due repliche leggono le stesse sei impronte su H: e producono JSON identici. Nessuna richiesta di ammissione o chiusura scientifica.
