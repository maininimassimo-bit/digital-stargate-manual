# BKL-046 · Coordinatore R4 con processi Windows e stato isolato

Il collaudo rilegge e verifica le impronte dei quattro file del coordinatore installato e usa la sua funzione di test con un registro isolato su O. Il coordinatore e i figli Python sono processi Windows reali. Il padre prende l'ora di creazione dal proprio handle di avvio e il coordinatore la verifica indipendentemente insieme al PID e alla parentela del processo.

Il caso ordinario ha ottenuto la ricevuta di rilascio dopo l'uscita a zero. Un secondo coordinatore sullo stesso registro di prova è stato respinto dal blocco esclusivo, seguito dall'uscita e dal rilascio del primo. I quattro casi negativi hanno trattenuto la prenotazione. Un figlio preesistente e un FILETIME dichiarato errato sono stati respinti prima dell'associazione. Una richiesta prima dell'uscita e l'uscita con codice 37 sono state respinte dopo l'associazione. La replica usa nuovi PID e prenotazioni e produce lo stesso riscontro aggregato. L'archivio include le ricevute della prima serie.

Il collaudo esercita l'identità, il blocco e il rilascio del coordinatore esistente. Per la prova Drizzle restano l'associazione al piano eseguibile revisionato, la custodia della UI e dei piani del processo originale e l'ammissione nel registro canonico. Il registro canonico è rimasto intatto e PixInsight non è stato avviato.
