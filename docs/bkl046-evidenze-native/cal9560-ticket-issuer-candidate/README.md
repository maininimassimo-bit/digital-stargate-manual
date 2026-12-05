# BKL-046 — Emissione del ticket CAL-9560 dopo il binding R4

L’emittente verifica la prenotazione, il record del processo originale, il FILETIME esatto e la corrispondenza della chiave con il trust. Il chiamante deve fornire le letture dai record trattenuti e verificare la vitalità dall’handle originale. Il segnale ticket.ready compare soltanto dopo la scrittura esclusiva e la rilettura del ticket e la seconda verifica del processo e dei record. Un esito interrotto consuma il tentativo e richiede ispezione.

Per riprodurre, concatenare ticket-issuer.cjs e test-tail.cjs. Eseguire il file con Node 24, passando la directory bkl046-saturation-window-guard-signed, uno staging locale vuoto e la directory del renderer v783. Il consumatore congelato ha accettato il ticket valido. Il collaudo usa record R4 della replica, osservazione di vitalità simulata e chiavi effimere. La prova non avvia PixInsight e non attesta un emittente di produzione.
