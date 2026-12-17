# BKL‑046 · Controllo spettrale indipendente su M20

Su DSG‑Shared ho confrontato i FITS pubblici MUSE e LVM già archiviati per la fibra 1658. Ho mantenuto il centro precedente e riletto 24.455 pixel MUSE entro un raggio di 17,65″. Ho integrato direttamente il flusso sopra il continuo, con 216 combinazioni appaiate di tre gradi del polinomio, tre esclusioni attorno alle righe, quattro larghezze delle finestre, tre traslazioni spettrali e pesatura uniforme o per varianza del solo continuo. Ho usato i centri spettrali nominali già stimati separatamente per i due strumenti.

Per [N II] 6583/Hα, MUSE varia da 0,60142 a 0,60393 e LVM da 0,53966 a 0,54074. Lo scarto fra strumenti è compreso fra 0,06104 e 0,06383 nelle misure appaiate. Anche il minimo MUSE supera il massimo LVM di 0,06068. Il risultato circoscrive l’effetto del metodo di integrazione locale. [Misura di riferimento e provenienza](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/6e870193cec430d5aa536b408d231b8033f41c0a)

L’intervallo è una sensibilità alle scelte di misura su una sola apertura. Restano da quantificare la covarianza, la calibrazione fra gli strumenti, le rispettive PSF e la rappresentatività del campo. Nessuna chiusura scientifica.
