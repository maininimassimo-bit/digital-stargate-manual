# BKL-046 · Covarianza NGC 1850 su tre nuove finestre

La stima usa solo 6490–6535 Å e 6600–6645 Å, con pari peso fra le finestre, e le aperture spaziali di parità opposta nello stesso ritaglio. La verifica usa 5100–5145 Å, 5500–5545 Å e 6000–6045 Å nei sei ritagli dei tre prodotti ESO. Sono stati valutati 228 casi per ampiezza. Restano nel rapporto 50 esclusioni di addestramento e 60 esclusioni nelle finestre di verifica per copertura insufficiente.

| Apertura | Mediana e P90, STAT | Mediana e P90, covarianza locale |
| --- | ---: | ---: |
| 1×1 | 10,9% e 27,2% | 9,0% e 24,3% |
| 3×3 | 20,6% e 33,7% | 9,3% e 23,7% |
| 5×5 | 23,6% e 35,5% | 11,9% e 30,3% |

Le soglie aggregate sono rispettate per 1×1 e 3×3. Nessuna ampiezza le rispetta in tutte e tre le finestre. Per 5×5 le tre finestre falliscono singolarmente. È una prova di trasferimento spettrale all’interno degli stessi ritagli, con aperture disgiunte. NOISE_FLUX/3 resta aperto.

Per riprodurre, eseguire `verifica.py` con runtime NumPy/Astropy, directory dei ritagli NGC 1850, `protocollo.json` del commit precedente `d39a4afeedd4c073d132c8856334dc063224af9f` per la selezione degli ingressi, il nuovo `protocollo.json` e un percorso di rapporto assente. Le due repliche sono identiche.