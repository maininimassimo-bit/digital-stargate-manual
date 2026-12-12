# BKL-046 MARS V2 · Verifica della politica DQ nella replica R4

Il banco usa i FITS fissati nel fascicolo V2 e verifica le parole chiave della politica DQ sui due prodotti Orion e sulle due istantanee M20. Il padre rilegge gli artefatti sotto custodia Windows. Il test usa una pipe attribuita al processo originale e il codice R4 installato con un registro isolato sul volume locale della VM.

In dieci scenari solo il caso nominale ha prodotto una ricevuta di rilascio, dopo uscita osservata a zero. La mancanza dell'impronta della politica DQ nel trattamento Orion ha bloccato l'invio del consenso M20. La stessa omissione nell'istantanea M20 successiva ha bloccato il permesso di chiusura e il rilascio, dopo che il consenso era già stato inviato. Entrambe le prove conservavano i pixel e le proprietà SPFC. Il caso con tutti i metadati validi e uscita 17 del padre ha mantenuto la prenotazione.

Il modello Orion, la diagnosi M20, le firme e la serializzazione XISF sono fixture. Il token del servizio e il salvataggio effettivo in PixInsight restano da qualificare. Il registro canonico è rimasto invariato, senza richiesta di ammissione.
