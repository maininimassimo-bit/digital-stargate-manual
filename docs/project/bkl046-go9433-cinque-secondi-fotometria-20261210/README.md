# BKL-046 — Registrazione delle due pose da cinque secondi

Il protocollo locale v471 non ha qualificato nessuna delle quattro regioni sulle due pose del programma 9018. Nella prima posa si trovano al massimo tre stelle per la stima e due di controllo per regione. Nella seconda non passa alcuna stella. Per questo motivo non sono stati emessi valori di flusso o rapporti da 1 a 5 secondi. Le esecuzioni dalle copie fisiche H e K coincidono byte per byte.

Questo risultato precisa il limite della ricerca precedente basata sul solo WCS. Il DQ zero si riferiva alle coordinate previste dal WCS e deve essere ricontrollato quando l'allineamento sarà qualificato. Il prossimo esame deve stimare un allineamento iniziale su un'area più ampia, con le stelle di controllo tenute fuori dal fit, e verificare la posizione dei picchi prima di misurare il flusso.

Le pose da 5 secondi riportano entrambe CCDGAIN 1 e data 17 aprile 2002. Le intestazioni riportano riferimenti flat distinti. A8 riporta CCDGAIN 2. Il rendiconto v474 conserva il fallimento del controllo astrometrico e mantiene aperta la validazione della linearità.
