# BKL-046 — Decisioni IA con grammatica di output

Il pilota locale su DSG-Shared ripete i 36 esiti del disegno precedente con gli stessi sei ingressi, gli stessi seed e gli stessi pesi. Temperature, top-p, budget di token e altri parametri sono identici. L'unico parametro di inferenza aggiunto è la grammatica che limita la risposta a una delle tre decisioni e a una confidenza intera fra 0 e 100. Il confronto verifica l'impronta di ogni prompt e l'identità di input, seed e risposta attesa.

| Esito | Senza grammatica | Con grammatica |
| --- | ---: | ---: |
| Risposte nel formato richiesto | 10/36 | 36/36 |
| Decisioni corrette nel formato richiesto | 3/36 | 14/36 |
| Decisioni errate con confidenza dichiarata almeno 90 | 4/5 ad alta confidenza | 16/25 ad alta confidenza |
| Astensioni corrette nei casi con evidenza mancante | 0/12 tentativi | 0/12 tentativi |

La grammatica rende leggibili tutti i 26 esiti che prima erano malformati. Sulle dieci coppie in cui entrambe le risposte erano valide, la decisione resta identica con lo stesso seed. Con il formato vincolato, in due dei sei casi la decisione continua a cambiare tra seed. In entrambi i casi con informazioni mancanti, i sei esiti vincolati rispondono REJECT invece di ABSTAIN.

La grammatica verifica la forma del messaggio e rende misurabili gli errori successivi. La verifica della sufficienza dei dati e il giudizio scientifico richiedono controlli distinti. La confidenza dichiarata dal modello resta descrittiva. Sono casi noti o sintetici, con zero unità indipendenti confermative. Nessuna chiamata a provider a pagamento, nessuna modifica dei pesi e nessun avvio di PixInsight.

Il fascicolo conserva gli esiti prima e dopo, le coppie per seed e i programmi. Il runtime e i pesi sono quelli verificati nel fascicolo precedente. [Pilota senza grammatica](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/7b0338419b2726c02e535a57143ffb3dd9dfb8c6)

Rapporto comparativo SHA-256 `e9d39d5566e37a21ce57a0a097062d2f6dd3a61468432d0a6f36b663bd0fc757`. Fascicolo `BKL046-IA-pilota-grammatica-locale-v1.zip` verificato su H fisico. SHA-256 `4ffed2dfc8caed996be7ef5e4d2ac853e7441b79b42431ad77a1a1fd62614af7`.
