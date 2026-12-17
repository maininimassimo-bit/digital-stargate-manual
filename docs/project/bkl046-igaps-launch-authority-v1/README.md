# BKL-046 · Autorità del launcher IGAPS

Il modulo verifica le firme di cinque ruoli distinti e le impronte fornite dal canale di fiducia. ARB riguarda l'impronta esatta del soggetto. RQ rinvia alla ricevuta ARB. Il deployment lega entrambe le revisioni a DSG‑Shared, ai manifest R4 e IGAPS e alle directory previste. L'enrollment fissa la richiesta, la scadenza e la chiave del supervisore.

Il flusso richiede al chiamante un consumo esclusivo dell'enrollment prima della richiesta al coordinatore. Un diniego interrompe il percorso. A seguito dell'ammissione verifica il binding del processo osservato, controlla di nuovo la scadenza e firma il ticket per il bootstrap. Richiede infine la rilettura del ticket con la stessa impronta.

Due repliche usano firme Ed25519 reali con chiavi effimere e simulano il coordinatore e la custodia. I quattordici controlli negativi includono chiavi di ruoli riutilizzate, ARB respinta, firma RQ estranea, ancoraggio RQ ad altra ARB, deployment su host diverso, enrollment scaduto o riusato, diniego, prenotazione alterata e rilettura incoerente. I test verificano quante volte sono state invocate le operazioni di ammissione, osservazione e deposito.

Il launcher deve fornire il consumo persistente, il canale autentico verso il coordinatore e la custodia del processo. Restano da congelare il soggetto completo e da ottenere le ricevute indipendenti. Il collaudo non produce approvazioni operative, admission o un avvio PixInsight.
