# BKL-046 MARS/ZTF v9 — collegamento all'autorità firmata

Il padre Python inoltra i permessi a un verificatore Node su un canale dedicato. Il verificatore applica le firme, le scadenze e l'ordine ARB e RQ già definiti dal contratto. Rilegge dal padre l'ammissione R4, il comando custodito, la finestra originale, l'uscita e la trascrizione terminale quando servono. Una risposta fuori sequenza, un comando diverso o una trascrizione alterata interrompono il canale. Il verificatore consuma soltanto ricevute firmate. Il fornitore delle ricevute è un'interfaccia distinta.

Il collaudo ha usato processi Python e Node reali con chiavi di prova effimere. La catena nominale ha restituito una decisione di rilascio, mentre un comando diverso e una trascrizione modificata dopo il permesso di chiusura sono stati respinti. La decisione del test non è stata inviata al guardiano canonico.

L'adattatore storico limita la firma all'operazione di qualifica UI BKL046_MARS_UI_QUALIFICATION_DSG_SHARED_1719_001. Su DSG-Shared l'operatore v13 era fermo e disabilitato durante la rilettura. Il firmatario da qualificare per questa candidata deve riconoscere BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC e firmare il comando e la ricevuta esatti secondo il nuovo contratto. Il collaudo non ha avviato servizi, richiesto ammissione o aperto PixInsight.
