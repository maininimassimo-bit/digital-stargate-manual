# BKL-046 · Prova di rilascio R7 dal processo padre al custode

Il banco avvia due processi Python e usa il canale Node e il parser passivo del launcher. Il primo pubblica un archivio fittizio con il publisher R7 e produce la prova nel risultato del comando exit. Il secondo acquisisce una prenotazione isolata ed esegue il controllo dei membri sul volume NTFS e il rilascio del medesimo registro. Il consumatore Node rileva la chiusura del padre, invia la prova originale e rilegge la ricevuta.

Nel caso nominale la ricevuta contiene esattamente la prova di tutti e tre i membri e active.json è assente. Se il marcatore è rimosso dopo exit, il custode conserva active.json e non produce ricevuta. Se il metodo del canale che espone il riscontro di uscita viene sostituito dopo exit, Node rifiuta il rilascio prima di contattare il custode. Entrambi i casi usano processi originali senza riutilizzare PID o prenotazione.

Il banco sostituisce la verifica iniziale di ammissione, il protocollo di trasferimento Job in questa fase e l’osservazione scientifica. Usa il medesimo publisher, il trasporto formale, la custodia dell’uscita, il controllo dei file e l’implementazione del registro R4 candidati. Il collaudo bootstrap separato verifica l’handoff prima dello startup del testimone. Nessun accesso al registro canonico, nessuna ammissione nativa e nessun avvio PixInsight.

Riproduzione su DSG-Shared usando node collauda.cjs con il percorso dell’eseguibile Python come primo argomento e un nuovo percorso JSON di output come secondo.