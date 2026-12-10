# Controlli di annullamento ai punti di ingresso SCM

Il controllore verifica che il ponte sia connesso, che i processi coincidano e che l'iscrizione sia in corso di validità prima di consegnare il mandato e durante entrambe le attivazioni SCM. Il controllo viene eseguito anche dopo aver scritto il registro di preparazione, immediatamente prima della chiamata di avvio.

Su DSG‑Shared, la replica ha verificato le ricevute su NTFS e simulato le chiamate SCM. Se il ponte cade prima della chiamata, il journal indica che la chiamata non è stata tentata e l'ImagePath precedente viene ripristinato. Se cade dopo l'ingresso, il journal conserva l'impronta del passaggio di custodia e indica che serve ispezionare lo stato prima di un nuovo tentativo. La procedura non deduce il rilascio della prenotazione. La consegna annullata prima della rinomina lascia il percorso libero, mentre quella annullata dopo conserva la coppia esatta dei record.

Restano l'integrazione nel nuovo manifest e il collaudo tramite il percorso elevato. Nessun servizio di produzione è stato avviato.
