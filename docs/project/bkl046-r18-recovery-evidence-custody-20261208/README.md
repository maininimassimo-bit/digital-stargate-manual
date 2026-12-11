# BKL-046, custodia delle evidenze di ripresa R18

Il recupero da un processo nuovo è in sola lettura. Riceve da una fonte di fiducia l'identità delle directory, l'identità e l'impronta del record di preparazione, l'identità del file di consumo e l'eventuale attestazione della ricevuta. Il banco consegna direttamente questi valori. Il verificatore apre le directory e mantiene gli handle mentre legge i record. Rifiuta alias, hard link, file sostituiti anche a byte identici e record mutati.

Il banco esegue tredici casi su NTFS in DSG-Shared. Nel caso valido il ritorno registrato è riconosciuto quando coincidono l'ancoraggio, l'intento e la ricevuta attestata. Negli altri dodici casi il recupero mantiene l'esito indeterminato o rileva una fonte non verificabile. Le prove includono rimozione, troncamento e alterazione dell'intento, sostituzione a byte identici, hard link, ricevuta priva di attestazione, ricevuta attestata poi rimossa o alterata, ancoraggio assente o alterato e sostituzione della directory.

Il controller verifica contenuto e identità dei file prima e dopo la lettura del processo nuovo. La riapertura di prova del lock esclusivo restituisce Win32 32. In tutti i casi il recupero mantiene la prenotazione trattenuta e produce un esito senza facoltà di ripresa o rilascio. Il banco costruisce le evidenze con identità sintetiche e mutazioni controllate.

Riprodurre su DSG-Shared con Python del firmatario, opzioni -I -S -B e collauda.py. Il banco e il processo nuovo eseguono i byte verificati del lettore. Restano da qualificare la provenienza e la persistenza della fonte fidata, le ACL operative, l'integrazione nel launcher e il recupero dopo un guasto di alimentazione. Nessun accesso al registro canonico, nessuna ammissione e nessun avvio PixInsight.

ARB e RQ hanno riprodotto i tredici casi su copie indipendenti in DSG-Shared. I verbali fissano le impronte del lettore, del banco e del rapporto. RQ fissa inoltre quella del verbale ARB. Il controller della replica detiene il lock durante le letture. La verifica della sua custodia nel canale operativo resta da qualificare.
