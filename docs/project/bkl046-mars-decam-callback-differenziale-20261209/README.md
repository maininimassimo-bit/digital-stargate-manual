# BKL-046 MARS · Verifica SPFC per il padre differenziale

Il padre storico DECam orchestra Orion e M20. Anche il verificatore SPFC storico seleziona il FITS solo in base al campo. Per il confronto differenziale serve un verificatore che distingua i tre ingressi dello stesso campo Orion.

`bind_product_verifier` riceve dal padre l'operazione, la prenotazione, la sessione, la richiesta, le tre invocazioni distinte e il controllo dell'ammissione. Associa ogni invocazione e braccio al rispettivo FITS congelato. Sul prodotto XISF confronta l'intera matrice e le coordinate WCS. Verifica l'ammissione sia prima della misura sia prima di restituire la ricevuta.

Su DSG-Shared il collaudo ha usato i tre FITS originali del protocollo e XISF sintetici. Ha verificato 8.376.324 campioni per braccio, respinto due prodotti con l'impronta valida ma riferiti al braccio sbagliato, sei vincoli di identità incoerenti e la perdita di ammissione durante il controllo simulato.

Il callback è disponibile per il padre candidato. Restano da estendere il piano e il trasporto, che oggi prevedono due stadi indicizzati per campo. La prova nativa richiede le revisioni e l'ammissione R4.

Per riprodurre, passare a `collaudo.py` un nuovo percorso di rapporto, i pacchetti Astropy/NumPy, la directory FITS verificata e la directory della custodia differenziale. [Custodia e decoder](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/3cf845aec414f1e385dc1d48799d7566c17a981d)
