# BKL-046 ? Collaudo del rilascio IGAPS aperture con R4 in replica

Il collaudo riusa i componenti del launcher dal soggetto 65f183c61bcaf1f8814522d8af6f88356632c17c6f462a2a5edffeff9c86fe55. Il guardiano esegue i byte installati del coordinatore R4 con uno stato isolato e un inventario applicativo di prova. R4 lega il padre effettivo tramite PID, FILETIME e handle Windows. Il padre processa il canale firmato, rilegge il sigillo, confronta le due copie su disco, quindi esce.

- Esito completo. Il confronto ha verificato 562 casi e 1.124 misure. La rilettura indipendente dei due depositi ha preceduto l'uscita normale del padre. R4 ha emesso una sola ricevuta di rilascio con codice 0.
- Contesto del deposito diverso. Il padre ha rifiutato FINISH. Il record attivo e gli originali della replica sono stati preservati.
- Firma estranea. Il padre ha rifiutato OPEN. La prenotazione e' rimasta trattenuta.
- Rilascio anticipato. R4 stesso ha risposto ORIGINAL_PARENT_NOT_EXITED mentre il padre era ancora attivo. La replica ha conservato la prenotazione senza una ricevuta di rilascio.

L'osservazione della finestra, l'inventario delle istanze PixInsight e i ticket operativi usavano fixture. Il test esercita direttamente il protocollo del guardiano e il canale firmato, con uscita e persistenza R4 reali su replica. L'ammissione canonica e la prova PixInsight sono ancora da eseguire.
