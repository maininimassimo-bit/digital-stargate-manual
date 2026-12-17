# Adattatore per le ricevute MARS/ZTF R3

L'adattatore lega ARB, RQ, deployment e operatore a un lotto derivato dal soggetto, dalle chiavi pubbliche, dall'attestazione, dalle decisioni e dalle finestre autorizzate. Ogni ruolo rilegge le ricevute precedenti dalla propria posizione prevista per il lotto. Il preparatore ne controlla firme e vincoli prima che l'adattatore acceda alla chiave del ruolo. La pubblicazione rifiuta la sostituzione del file.

Il collaudo ha usato il volume O: della VM DSG-Shared, un commento simulato e quattro chiavi effimere. Le quattro ricevute di prova sono state rilette dal verificatore effettivo della sonda R3 senza consumare una prenotazione. I sette casi aggiunti coprono il lotto comune, la rilettura, il tentativo duplicato, il predecessore assente o alterato, il commento diverso e la modifica della finestra. Per riprodurre il collaudo, passare a collauda.cjs i percorsi effettivi di subject.json, trust.json, commento-per-Owner.txt, autorita-sonda.cjs e della directory per la replica.

Restano l'acquisizione autentica del commento GitHub, la configurazione protetta del chiamante SCM, la custodia con i token dei quattro ruoli, le revisioni e il collaudo in Sessione 0. La replica usa directory per ruolo, senza attestare le ACL di produzione.
