# BKL-046 — Composizione dei controlli prima di abilitare il servizio MARS

v432 collega la macchina a stati v424, i controlli SCM v425 e la rinomina NTFS v430. Richiede una ricevuta con l'impronta attesa e un intento persistito prima della disabilitazione. Dopo la rinomina e prima di consentire avvii su richiesta rilegge identità del contenitore, riscontro di custodia R4 e configurazione del servizio. Richiede inoltre la verifica dei 804 file e 866 descrittori prevista da v431.

Sul caso positivo le tre modifiche SCM sono state simulate. Le rinomine sono state eseguite su NTFS e la replica della sonda è rimasta integra. Una ricevuta difforme ha fermato la procedura prima della prima modifica. Una difformità di rilettura e una variazione simulata di R4 hanno impedito l'abilitazione. La macchina a stati segnala esito non confermato quando il riscontro R4 diverge.

Serve un chiamante amministrativo revisionato che acquisisca il blocco reale, la custodia R4 completa, il rapporto della sonda e i descrittori da handle. Il componente non espone un avvio da riga di comando e il collaudo ha usato dati sostitutivi per questi ingressi. Il servizio non è ancora installato. Nessuna modifica R4 o esecuzione PixInsight.
