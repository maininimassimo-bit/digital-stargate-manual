# BKL-046 | Nuclei di emissione nelle nuove aperture 30 Doradus

La ricerca riusa il rilevatore e il fit gaussiano del lavoro precedente. I due centri da 3″ e 5″ sono quelli fissati dalla copertura WFC3/DeMCELS. In ciascuna ricerca sono esclusi il campo centrale già esaminato e le posizioni dei 23 candidati precedenti. Le pose MUSE di scoperta e di verifica restano distinte. I confronti usano i ritagli estesi e i pixel originali delle due tessere DeMCELS sottratte di continuo.

A818 produce otto candidati intorno al centro da 3″ e sette intorno a quello da 5″. Poiché le finestre si sovrappongono, sono **otto posizioni distinte**. La ricerca da C003 non restituisce candidati con gli stessi criteri. Un solo nucleo supera i controlli in entrambe le pose MUSE A. Le FWHM adattate sono 2,04″ e 2,03″, superiori alle larghezze stellari MUSE nel continuo vicino a Hα già misurate. Lo stesso nucleo rimane sotto la soglia del fit in entrambe le tessere DeMCELS.

Nessun candidato supera i controlli in tutti e quattro i prodotti. Questo campione non fornisce quindi un profilo puntiforme comune per qualificare il confronto. In particolare i massimi non accettati possono includere strutture estese, e la prova lascia aperta una misura indipendente della PSF del prodotto sottratto.

Due esecuzioni hanno prodotto lo stesso JSON. Il programma richiede la radice dell'archivio coordinatore, i runtime NumPy/Astropy e SciPy, il rapporto congelato Nuove-Aperture-Copertura e un nuovo output. [Confronto del continuo e dei profili MUSE](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ae980c8dcbedd888c31f5372032744758e2ccaed)
