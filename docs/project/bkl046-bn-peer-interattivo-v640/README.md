# BKL-046 — Trasporto della sfida per il peer interattivo

Il launcher di prova e il kernel interattivo comunicano attraverso un named pipe con identificativo casuale. Il peer accetta una sola sfida per la richiesta iscritta e verifica operazione, piano, avvio di Windows e sessione. Firma la disponibilità solo dopo che Computer Use ha verificato il testo e acquisito una schermata del testimone. Il launcher verifica la firma, la sfida e la scadenza. Nessuna decisione o chiave di produzione è stata usata.

Su DSG-Shared, nella sessione 2, una sfida reale ha prodotto una ricevuta verificata e la ripetizione della richiesta è stata respinta. Il banco del trasporto ha respinto anche una sfida per una sessione diversa. I 21 casi del verificatore includono lo scarto temporale accettato e quello respinto. Nel collaudo preliminare il confronto esatto degli orologi causava rifiuti intermittenti. Il verificatore aggiornato ammette 250 ms di scarto nel confronto dei timestamp tra i due processi e continua a imporre la scadenza originaria a chi richiede la prova.

Il peer è rimasto attivo nel kernel durante lo scambio e il testimone WinForms è stato chiuso al termine. Restano da qualificare l'installazione dell'ancoraggio e la continuità del peer tra preflight, acquisizione e chiusura del processo PixInsight ammesso da R4. Nessuna ammissione canonica e nessun avvio PixInsight.

[Riscontro live](riscontro-live.json) · [Trasporto](canale.cjs) · [Autorità](autorita.cjs)
