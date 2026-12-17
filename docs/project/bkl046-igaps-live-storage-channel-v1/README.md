# BKL-046 · Collegamento tra storage numerico e verifica della prenotazione

Lo storage Node interroga il verificatore Python su pipe ereditate. Il worker gestisce le risposte mentre il callback dello storage attende. Apertura e verifiche successive sono sequenziali, con dimensione limitata e timeout. Un esito negativo rende inutilizzabile il canale. Il processo Python mantiene gli handle Windows e ricontrolla i record R4 prima di restituire il binding richiesto dallo storage.

Due repliche usano il codice installato del coordinatore con un registro di prova. Fino a quando il testimone resta vivo, il flusso scrive 32 piani campione provenienti dal collaudo numerico già verificato. Dopo la chiusura ordinaria del testimone, la scrittura successiva fallisce, il retry viene respinto, i 32 piani restano disponibili e il sigillo è assente. Il custode replica attende il proprio comando di rilascio.

Il collaudo integrato copre l'interruzione del deposito su uscita del processo. Il deposito completo di 2.660 piani è stato collaudato separatamente con autorità simulata. Restano da collegare l'adattatore PJSR al trasporto con il supervisore e da qualificare a pieno carico il launcher con il contesto autenticato e la sessione nativa. Il registro canonico non è stato usato e PixInsight è rimasto chiuso.
