# BKL-046 MARS ZTF v9 — Canale del firmatario

Il processo padre R4, il firmatario e l'osservatore sono tre processi distinti.
Due named pipe locali attribuiscono ogni scambio ai processi attesi. Il padre
invia la prova completa di uscita per la sola richiesta di rilascio. Il
firmatario confronta la prova con la richiesta, poi verifica l'osservazione
indipendente prima di accedere alla chiave di prova protetta da DPAPI.

La sequenza firmata ha chiuso la finestra Qt e rilasciato la prenotazione in
replica. Alterare il PNG ha lasciato la finestra aperta e bloccato l'accesso alla
chiave per la chiusura. I 7 casi usano un registro separato e codice del
coordinatore verificato all'origine e riletto, con lo stesso hash, dalla copia
locale di prova. Restano il servizio ristretto di Sessione 0 e l'avvio nativo.
