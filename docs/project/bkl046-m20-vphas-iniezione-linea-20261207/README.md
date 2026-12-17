# BKL-046 · Iniezioni accoppiate VPHAS+ Hα/r

Il controllo usa il fondo misurato nei 325 pixel SHASSA comuni alla coppia VPHAS+, a ZTF e a PS1, con supporto congelato e confidenza VPHAS+ almeno 90. Si aggiunge un segnale noto ai valori NB_659 e una quota del segnale a r, rispettando i due estremi del rapporto in ADU derivato dai 162 scenari spettrali. Il continuo iniettato è nullo, proporzionale o a colore spazialmente variabile. Il confronto accoppia ogni iniezione a un controllo con lo stesso continuo e senza la riga iniettata. Le regressioni stimano tre quadranti e valutano il quarto. Si confrontano un piano affine, un piano con r e coefficienti stimati di nuovo, e un piano con r e coefficienti congelati sul campo originale.

Il protocollo fissa tre morfologie, due ampiezze e quattro posizioni. Su 216 combinazioni, 90 raggiungono il minimo di 12 pixel grossolani e 126 rimangono esplicitamente senza misura. Nei 30 casi validi senza riga in r, tutti i modelli restano entro il 5% per flusso firmato, proiezione della forma ed errore L2 normalizzato. Con la riga anche in r, nessuno dei 60 casi validi resta entro il 5% per tutte e tre le misure con il termine r. L'errore L2 è circa 7,3–14,1% stimando nuovamente i coefficienti e 8,6–14,1% con i coefficienti congelati. Il piano da solo conserva la riga iniettata entro il 5% nei 90 casi misurabili, mentre non effettua una sottrazione del continuo.

L'iniezione avviene sulla griglia grossolana dopo aggregazione dei pixel. Restano da verificare la propagazione della PSF, le maschere a livello di immagine e il comportamento su morfologie con copertura scarsa. Il risultato è un controllo accoppiato con segnale noto e non attribuisce causalmente al continuo la correlazione osservata nel cielo. Il criterio scientifico resta aperto. I due replay hanno dato byte identici.

Per riprodurre usare `python -I -S -B inietta.py <radice-fonti-BKL046> <scratch> <cartella-FITS-VPHAS> <riscontro-nuovo.json>`.

- [Confronto con i pixel VPHAS+](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/2204369678c3ee85847617ad5aecd2b80fb0fae9)
- [Sensibilità spettrale alla sottrazione di riga](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e52633fcb448cd734aef44c6bdb2401c59d6f89d)
