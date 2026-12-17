# BKL-046 MARS ZTF v9 — Collaudo congiunto della sonda

Un processo osservatore indipendente ha verificato la ricevuta e il PNG della
finestra Qt prima di firmare la chiusura e ha verificato l'uscita dallo stesso
handle prima di firmare il rilascio. Il firmatario ha validato le osservazioni
ricevute sul named pipe Windows prima di usare la chiave Ed25519 di prova
protetta da DPAPI. Il guardiano R4 ha emesso il rilascio nel registro in replica.

Una modifica del PNG dopo la pubblicazione ha lasciato la finestra attiva e
bloccato l'accesso alla chiave di chiusura. Il contatore di un accesso appartiene
alla precedente firma START, completata prima del caso di rifiuto. Sono state
ripetute le regressioni di chiusura e rilascio.

Il test ha creato la finestra Qt prima di simulare la richiesta START. Il dato
scientifico proviene dalla fixture e il firmatario è in sessione interattiva.
Il servizio ristretto in Sessione 0 e l'avvio nativo restano da qualificare.
