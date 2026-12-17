# BKL-046 MARS DECam · prova firmata della finestra interattiva

Windows esegue i servizi nella sessione 0. La finestra del programma viene verificata nella sessione interattiva da un osservatore separato. Il verificatore genera una sfida casuale valida cinque secondi. La risposta Ed25519 lega la sfida al soggetto, alla prenotazione R4, alla sessione e all'identità Windows del padre e della finestra, oltre alle impronte della schermata e dei riscontri terminali. Il verificatore usa la chiave pubblica fissata nel pacchetto e rilegge la prenotazione dopo la risposta.

Su DSG-Shared, un processo separato ha verificato una finestra Qt reale in sessione 2 per mezzo di Win32. Sono stati respinti il riuso della risposta, una chiave diversa, un HWND non osservato, una schermata difforme, la deriva della prenotazione e una risposta oltre la scadenza.

La firma di collaudo usa una chiave effimera e i record di prenotazione sono simulati. Per la produzione restano da attestare la chiave indipendente dell'osservatore, collegare la verifica al broker del servizio e qualificare il passaggio effettivo dalla sessione interattiva alla sessione 0. Nessuna ammissione canonica e nessun avvio di PixInsight.

[Isolamento della sessione 0 e comunicazione con il desktop interattivo](https://learn.microsoft.com/en-us/windows/win32/services/interactive-services)
