# BKL-046 | Apertura canonica della candidata IGAPS v6

Su DSG-Shared, il codice effettivo di ingresso della candidata ha
verificato tutti i 57 file vincolati in ciascuna delle due build.
Ha riletto CURRENT, il manifesto R4, il coordinatore e l'adattatore
installato, confrontandoli con le impronte del loader. Entrambe
le build rifiutano un identificativo di soggetto differente.
Due esecuzioni hanno prodotto la stessa ricevuta.

Il soggetto verificato è
`f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766`.
Nei commenti e nelle revisioni GitHub delle PR 627 e 659 esaminati
non risultano riferimenti a questa impronta. Il pacchetto è
disponibile nel commit `0f16e541ad0f65f0c9f2f9a9ea27804838374ba8`.

Per procedere servono le chiavi pubbliche Ed25519 attestate per i
cinque ruoli previsti dal contratto. ARB firma il soggetto esatto
e RQ vincola anche l'impronta della ricevuta ARB. La distribuzione
vincola entrambe le ricevute, l'host, le directory della prova, il
manifesto R4 e quello degli ingressi. L'iscrizione vincola la
distribuzione e la chiave pubblica del supervisore, con durata
massima di un'ora. Il coordinatore R4 decide l'ammissione solo
dopo queste verifiche. La prova qui documentata si ferma
all'apertura della candidata e non richiede ammissione.
