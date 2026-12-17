# BKL-046 MARS/ZTF — ricevuta Orion v2 con osservazione Gaia

Nella candidata v6 la dichiarazione di Orion comprende SHA-256 e lunghezza dell'osservazione Gaia. Il padre confronta la dichiarazione con i pin del tentativo e richiede all'adattatore di custodia l'identità NTFS, la lunghezza e lo SHA-256 originali. La prova Orion contiene l'impronta della dichiarazione. Il consenso M20 resta agganciato all'impronta di quella prova e quindi anche a Gaia. La coppia client-padre usa la versione 2 per dichiarazione, prova e rilettura Orion.

Due assemblaggi indipendenti riproducono gli stessi byte. Il banco Node arresta la sequenza prima di M20 se la prova Orion si riferisce a una diversa osservazione Gaia. Il banco Node–Python accetta il caso nominale e respinge il formato storico, il digest Gaia diverso e un'identità NTFS diversa restituita dalla custodia. Il banco di interoperabilità usa pipe di processo reali e simula la rilettura della custodia.

La candidata richiede la composizione con l'adattatore Gaia e la custodia del launcher, la revisione indipendente e il collaudo SCM prima di chiedere l'ammissione R4. Nessuna esecuzione PixInsight o chiusura scientifica.
