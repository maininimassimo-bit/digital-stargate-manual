# BKL-046 · Parent MARS v343 e custode R4 su replica

Il codice R4 installato ha acquisito una prenotazione su un registro temporaneo di O. L’adattatore FD3 installato ha avviato il parent candidato dopo LEASE_READY e il custode ha riconosciuto il suo PID e il tempo di creazione. Il parent ha ricevuto i record prodotti dal custode e ha riletto i materiali fissati prima di fermarsi al testimone, a monte del lifecycle PixInsight.

Il rilascio del trasporto è stato respinto mentre il parent era vivo. Dopo l’uscita del testimone il canale di produzione ha continuato a respingere il rilascio perché mancava un esito applicativo. Una chiamata separata all’adattatore della sola replica ha poi verificato il rilascio del trasporto, il codice d’uscita zero e la scomparsa di active. Il rapporto conserva acquisizione, originale e ricevuta della replica. L’impronta del record attivo canonico è rimasta identica.

Per riprodurre usare collauda.cjs con la candidata archiviata, una nuova directory vuota su O con prefisso MARS-v343-fixture-R4-, il Python assoluto e testimone.py. Il test non attesta un esito SPFC, MGC o una revisione per la produzione. [Passaggio FD3](../mars-decam-v343-fd3-preflight-20261203/README.md)
