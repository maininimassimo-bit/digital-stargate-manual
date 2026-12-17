# BKL-051 F06 | Verifica prima della candidatura di produzione

Il Node e il Python correnti su DSG‑Shared hanno superato le verifiche di impronta. Coincidono anche i 24 file del manifest launcher e i sei file del coordinatore R4 canonico richiesti dal launcher, inclusi CURRENT.json e le ricevute R4. Dalla sessione 2 il processo di preflight ha visto la sessione 0. Il controllo operativo esatto si è fermato con F06_RUN_PROCESS_INVENTORY, perché è visibile un’istanza PixInsight già in corso. Il registro attivo appartiene a BKL-046. Il PID del custode registrato non era presente nell’inventario. Questi riscontri non giustificano il rilascio del record.

Il bootstrap di collaudo esaminato contiene un’impronta di fixture. Il verificatore ha respinto la relativa stringa di collaudo usata come documento di fiducia. Il materiale verificato non include un insieme di chiavi di produzione attestato per questo pacchetto. Le ricevute del coordinatore R4 e quelle della fixture coprono soggetti distinti dal launcher operativo.

## Materiali richiesti nell’ordine previsto dal codice

1. Il documento canonico DSG_BKL051_F06_TRUST_V2 con quattro chiavi pubbliche Ed25519 distinte, ARB, RQ, Owner e supervisore, e l’impronta SHA-256 confermata dal canale di attestazione. Il file di fiducia e l’impronta entrano nel congelamento. Le chiavi private restano presso i rispettivi firmatari.
2. Il bootstrap congelato per il Python corrente, con directory di output e ledger di produzione verificati su O:. I pin del bootstrap e il manifest dei 24 file determinano il soggetto DSG_BKL051_F06_REVIEW_SUBJECT_V2. Le impronte delle fixture non valgono per questo soggetto.
3. La ricevuta ARB sul soggetto e sull’operazione esatti, poi la ricevuta RQ che riferisce lo SHA-256 della ricevuta ARB.
4. Il grant Owner con le impronte di entrambe le ricevute, del piano e della sua approvazione, finestra di validità e limite di un avvio. Il supervisore firma separatamente le evidenze grafiche per la richiesta ammessa.
5. Conclusa la riconciliazione della prenotazione precedente secondo R4, nuovo preflight nella stessa sessione e richiesta al coordinatore canonico. L’avvio nativo dipende dalla sua ammissione.

Lo script di questo dossier invoca soltanto la funzione di preflight e i lettori di inventario. Non avvia il launcher, non firma ricevute e non apre una prenotazione. Riprodurre con Node del runtime fissato e argomenti directory del launcher, percorso Python e numero di sessione Windows.
