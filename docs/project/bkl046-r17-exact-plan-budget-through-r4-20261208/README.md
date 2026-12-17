# BKL-046 · La stessa durata del piano lungo Node, custode e padre

Il banco collega i lettori del piano al passaggio di custodia del job. Node vincola il file al pin del descrittore e allo SHA-256 nello scope. Il custode legge lo stesso file tramite handle protetti e verifica la durata prima della prenotazione. Il padre rilegge autonomamente i byte prima di pubblicare l'identità FD3 e usa la stessa durata per accettare il pacchetto FD4 e confermare su FD5.

| Caso | Prenotazione | Conferma del rilascio |
| --- | --- | --- |
| Piano integro, durata viva, archivio integro | Rilasciata | Sì |
| Scadenza prima della ricevuta | Trattenuta senza ricevuta | No |
| Scadenza dopo la ricevuta | Trattenuta con ricevuta | No |
| Piano alterato dopo il controllo Node e prima del custode | Assente | No |
| Piano alterato dopo l'acquisizione e prima del controllo del padre | Trattenuta senza ricevuta | No |
| Durata alterata nel pacchetto FD4 dopo entrambe le letture | Trattenuta senza ricevuta | No |

I casi di alterazione sono respinti prima di preparare l'archivio e non inviano RELEASE. Il banco esegue un job Windows e un padre testimone con il canale formale candidato e un registro R4 isolato. Il riferimento del piano è fissato dal banco. Il soggetto proposto non ha ricevuto approvazione operativa e il collegamento al descrittore autenticato del launcher di produzione resta da completare. Nessuna ammissione canonica e nessun avvio PixInsight.

Riproduzione su DSG-Shared, da copia estratta, con Node del runtime Codex:

    node banco.cjs replica.json O:\dsg-shared-runtime-v3