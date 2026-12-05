# BKL-046 · Marcatore terminale e ricevuta di uscita firmata

Il corpo PJSR emette una sola riga terminale dopo il sigillo di 2.660 piani e l'uscita ordinaria del bridge. La riga lega richiesta, prenotazione, soggetto, ammissione e impronta dell'inventario. Il supervisore confronta la riga esatta con il sigillo, l'acquisizione e l'identità della finestra osservata.

Il firmatario richiede prima la conferma del terminale. Emette la ricevuta una sola volta dopo l'uscita ordinaria sullo stesso handle, la rilettura coerente del registro e la verifica temporale. Il lettore verifica la firma Ed25519 e l'impronta del contesto atteso prima di restituire i byte al verificatore post-uscita.

Due repliche usano le acquisizioni e i verbali di uscita dei testimoni Windows già verificati. La console e l'archivio del collaudo sono simulati. Le firme sono reali con chiavi effimere. I dodici casi negativi comprendono sigillo assente, bridge anomalo, riemissione, terminale assente o duplicato, finestra o marcatore estraneo, identità di uscita diversa, prenotazione persa, ricevuta di errore, firma estranea e contesto diverso.

Restano da legare la console nativa e l'emittente del supervisore alla stessa istanza ammessa, poi qualificare la catena completa e ottenere le revisioni. Nessun avvio PixInsight o richiesta di ammissione nel collaudo.
