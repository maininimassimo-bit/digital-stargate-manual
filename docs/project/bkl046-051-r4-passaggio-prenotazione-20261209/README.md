# Prenotazione R4 dopo il passaggio tra generazioni

Il collaudo esegue il codice del candidato R4 su NTFS locale in DSG-Shared. Il selettore della replica precede il controllo delle identità del registro, di `CURRENT.json` e del blocco. Il candidato acquisisce la prenotazione, lega un processo testimone mediante PID, processo padre e istante di creazione, quindi legge il codice di uscita dall'handle Windows. Con uscita 0 verifica la ricevuta e la rimozione di `active.json`. Con uscita 37 verifica la persistenza della prenotazione e l'assenza della ricevuta di rilascio.

Il collaudo ripete le quattro interruzioni del passaggio e respinge un selettore alterato, un `CURRENT.json` cambiato e una prenotazione preesistente. Nei casi di rifiuto prima dell'acquisizione verifica che il candidato si fermi prima della scansione e che non crei ricevute.

L'adattatore del selettore vive nel collaudo. La policy viene passata in memoria al decodificatore del candidato e valida identità NTFS reali della replica. Il test copre il ciclo interno della prenotazione, con processo Windows reale e scanner di prova. Rimangono da integrare l'adattatore nell'ingresso R4 e la custodia del selettore con l'identità di servizio. Il collaudo non ha usato il registro canonico, richiesto ammissioni native o avviato PixInsight.
