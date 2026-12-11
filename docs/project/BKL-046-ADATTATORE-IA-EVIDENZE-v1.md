# BKL-046 · Contratto locale dell'adattatore IA

I collaudi usano lo stesso contratto runtime, decisioni archiviate e un modello fittizio. Separano le modifiche allo schema e al trasporto dalle prestazioni del modello. Ogni passo conserva l'esito negativo e la verifica di ripetizione.

| Passo | Riscontro |
|---|---|
| Schema per azione | Su 1.680 decisioni archiviate passano le 16 valide, inclusi sette STOP. I disaccordi fra schema e runtime scendono da 43 a 2. Il runtime continua a respingere due prove identiche. |
| Richiesta e risposta | La risposta deve corrispondere alla richiesta, al modello e allo stato. Il collaudo respinge sette casi di scambio, alterazione, incompletezza o riuso. |
| Custodia transazionale | Due processi concorrenti producono una sola ricevuta. Un arresto prima del commit lascia la richiesta ripetibile. Dopo il commit la riapertura riconosce il riuso. |
| HTTPS locale | Si respingono nove casi di certificato, indirizzo, HTTP, tipo o lunghezza e correlazione errati. La risposta valida produce una ricevuta verificata dopo la riapertura. |

Per una futura integrazione, mantenere il controllo per azione e il controllo runtime sullo stesso stato. Distinguere provenienza del canale, legame con la richiesta, decisione del runtime e registrazione. Richieste senza ricevuta confermata, risposte incomplete o identificativi riutilizzati non autorizzano azioni. La prova transazionale ha riguardato il database locale. La prova TLS ha usato una fiducia effimera e un server simulato.

I [fascicoli di replay](bkl046-adapter-boundary-replay) contengono codice e rapporti ripetuti. Il [file di conoscenza](BKL-046-CONOSCENZA-ADATTATORE-v1.json) fissa le impronte e indica due dipendenze storiche esterne ai fascicoli pubblicati. Restano aperti il comportamento del provider e del modello effettivi, la custodia operativa, le unità indipendenti e le azioni native ammesse. Nessuna chiamata a provider o prova PixInsight è attestata da questi riscontri. VERSION_BACKEND/2 resta aperto.
