# BKL-046 · SMP31 · Recupero del nucleo sulla nona posa satura

Si verifica c4d_190109_050549 (810113, 800 s) contro il riferimento
da 590,7106 s già usato. I candidati sono le sei pose brevi
originarie e la posa breve appena recuperata c4d_190109_045932.
Per le due nuove pose si accoppiano le elaborazioni req con req
e vx con vx. Le sei pose brevi originarie restano nelle versioni
archiviate della prova precedente.

Il kernel gaussiano di trasferimento deriva dalla differenza di
covarianza misurata sulle stesse stelle. Si ammettono solo
convoluzioni di allargamento a covarianza positiva, con scala
e registrazione stimate sulle stelle e supporto della maschera
verificato. In entrambe le versioni passano gli stessi tre
template, incluso il nuovo. Le quattro esclusioni per versione
sono conservate nel rapporto.

| Versione | Scarto integrato a 2,5″ | Somma degli scarti assoluti per pixel a 2,5″ |
| --- | ---: | ---: |
| req, tre coppie | −0,61% / +1,22% | 12,05–13,31% |
| vx, tre coppie | −0,58% / +1,51% | 12,07–13,55% |

A 1,5″ tutte le coppie superano il 5% sul flusso integrato.
A 2,5″ passano tutte sul flusso integrato e nessuna sullo scarto
spaziale assoluto. Con il template nuovo, lo scarto integrato a
2,5″ è +0,37% per req e +1,51% per vx. I due valori derivano
dalla stessa posa lunga e dalla stessa posa breve. Non sono
repliche osservative indipendenti.

La prova estende il controllo gaussiano originario a una posa
satura aggiuntiva. Non prova il trasferimento dei kernel
empirici né la verità spaziale a risoluzione nativa. Il
riferimento lungo è unico e ottenuto in un'altra esposizione.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
074bc6505e09efe8951695c9286310600a527e27fa159ec83f7507b5cc534413.
