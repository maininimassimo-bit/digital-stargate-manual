# BKL-046 — Sorgenti del broker MARS V2 per SCM v413

Il carico SCM v372 verifica un'impronta del worker precedente. Il launcher richiede una ricevuta V2, inclusi il challenge e il profilo soggetto. Il pacchetto sorgente fissa il worker V2 esatto, le relative dipendenze e il dispatcher. Nel carico cambia solo il pin del worker. L'host riusa il codice predisposto per passare il pin della configurazione del worker. I due eseguibili Python e Node vengono verificati contro il manifest della sonda.

Con l'invocazione Node estratta dal carico effettivo, i controlli hanno respinto PID incoerente, azione diversa da ACQUIRE e pacchetto fuori dalla rappresentazione canonica. Il pacchetto formalmente valido è stato respinto fuori dalla directory protetta. L'host avviato nella sessione ordinaria ha risposto PJSR_SERVICE_TOKEN. Due repliche hanno prodotto lo stesso riscontro. Il record R4 attivo conserva la stessa impronta.

Il pacchetto contiene dieci sorgenti convalidate e nessun materiale di firma. La prova copre il montaggio offline e i rifiuti. Restano da qualificare la sonda sotto il token SCM reale, la configurazione protetta del worker, la custodia DPAPI, l'installazione di produzione e il ciclo nativo con ammissione R4. Nessuna autorizzazione emessa, nessuna ammissione e nessun avvio PixInsight.
