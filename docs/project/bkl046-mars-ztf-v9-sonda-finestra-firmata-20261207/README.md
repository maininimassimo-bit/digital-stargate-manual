# BKL-046 MARS ZTF v9 — Identità firmata della finestra

Nella ricognizione della prima sonda la classe Windows può essere osservata
dal launcher e dall'osservatore indipendente. Il titolo atteso è esplicito.
Il permesso di chiusura firma anche il digest della finestra effettiva, con
titolo, classe, thread e identità del processo. Il digest è richiesto anche
per il rilascio. Il controllo impedisce che una diversa finestra o un record
alterato possano riusare il permesso.

La replica usa una finestra Qt reale e chiavi di prova. Ha scoperto la classe,
verificato la chiusura e rilasciato la prenotazione della replica. Una modifica
del record della finestra o del PNG ha lasciato il testimone attivo e bloccato
la lettura della chiave di chiusura. Un'evidenza storica separata riporta il
titolo PixInsight senza riportare la classe nativa (SHA-256
aceb8c03599b5706bf5dce5af3bcb0f2d2e1c4e80934c696c3c5dd7dd387f457).
Il servizio di produzione e la finestra PixInsight 1719 restano da qualificare.
