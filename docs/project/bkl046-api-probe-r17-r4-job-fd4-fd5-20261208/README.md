# BKL-046 · R17-01 · Trasferimento Job Object sul canale FD4/FD5

Il banco riusa l'adattatore Node R18 R2 e il custode Python candidato a impronte fissate. Il nuovo mittente FD4 aggiunge un handle temporaneo per Job Object al messaggio della stessa operazione, prenotazione, identità del padre e identità del custode. Il ricevente respinge alias con gli handle già trasferiti, verifica che l'handle sia privato e che il job abbia il flag di cancellazione atteso. FD5 conferma esplicitamente la verifica. Il padre crea il testimone sospeso, controlla il job e chiude l'handle temporaneo prima di autorizzare la ripresa. In questo banco il messaggio viene preparato da un innesto del custode in replica.

| Scenario | Passaggio accettato | Testimone ripreso | Effetto |
| --- | --- | --- | --- |
| Custode vivo | Sì | Sì | Sì |
| Perdita del custode dopo la restituzione dell'handle temporaneo | Sì, prima della perdita | No | No |
| Handle job coincidente con l'handle del custode | No | No | No |
| Operazione diversa dalla prenotazione | No | No | No |
| Conferma FD5 soppressa dopo la ricezione | No | No | No |

Un primo banco con pacchetto fuori ambito ha rilevato che il padre restava in attesa su FD4. Il mittente candidato ora chiude il proprio lato del pipe in caso di rifiuto. Il padre osserva EOF, respinge il frame incompleto ed esce. Nel test della conferma mancante, il banco sopprime la scrittura FD5 e verifica che l'adattatore non restituisca il padre come pronto. I cinque casi hanno preservato la prenotazione di replica e non hanno scritto una ricevuta di rilascio.

La prova copre il trasporto effettivo Node/Python e usa un testimone innocuo al posto di PixInsight. L'adattatore di produzione, il registro canonico e il piano scientifico rimangono fuori dalla scrittura. Resta aperto il comportamento se si perde il padre con il processo già ripreso. Il canale convalida i diritti osservabili dell'handle nel contesto dell'origine fidata e non fornisce un identificatore persistente del job senza nome.

Da copia estratta su DSG-Shared, con Node, Python del firmatario e il sorgente FD3 fissato dal banco R17:

    node banco.cjs replica.json O:\dsg-shared-runtime-v3

La generazione usa prepara-banco.py e i sorgenti originali fissati per SHA-256. Nessuna ammissione canonica e PixInsight chiuso.
