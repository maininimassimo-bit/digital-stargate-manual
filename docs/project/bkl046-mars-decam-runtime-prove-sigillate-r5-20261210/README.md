# Runtime delle ricevute con prove pubbliche sigillate

Il pacchetto contiene 83 file. Rispetto alla versione a 80 file, cambia l'ingresso del servizio e si aggiungono l'adattatore di attestazione, il suo verificatore e le cinque prove pubbliche raccolte in un singolo file. Il servizio usa la copia delle prove contenuta nel proprio runtime. Il trust resta vincolato ai byte pubblicati e all'attestazione del titolare su GitHub.

Il collaudo ha costruito e installato il pacchetto in replica NTFS, ha invocato dalla copia installata lo stesso controllo usato dal servizio e ha verificato la lettura delle prove per i quattro SID ristretti tramite AccessCheck. Ha rifiutato il pacchetto precedente, le prove alterate e l'avvio diretto del servizio dalla replica. L'interrogazione remota è stata eseguita con il token interattivo.

Lo ZIP verificato su H e K contiene le prove pubbliche con i SID locali. La pubblicazione GitHub contiene codice, manifesto e riscontro. Il collaudo con il token reale in Sessione 0 e l'integrazione dei verdetti firmati restano da eseguire.
