# BKL-046 · Collaudo integrato del deposito IGAPS con R4 replica

Il collaudo collega il corpo bilineare e l'adattatore PJSR, eseguiti con API simulate in Node, al deposito reale su disco. Per ogni operazione il deposito usa la verifica di un custode e di un processo originale Windows reali, con il sorgente R4 installato e un registro replica. L'inventario numerico e il sigillo legato al binding sono riletti. Dopo l'uscita ordinaria del processo, il canale nega nuove autorizzazioni. Il rapporto del comparatore viene confrontato con il riferimento indipendente già congelato.

Il client PJSR ExternalProcess e il protocollo Node sono qualificati a parte su pipe simulate, con risposte frammentate. Il protocollo lega l'apertura a richiesta, prenotazione, soggetto e impronta dell'ammissione. I controlli negativi coprono sequenza, superamento del limite, timeout, codifica non canonica e richiesta estranea. Il client accetta uno stream già in custodia. Il server richiama le operazioni di uno storage già autorizzato.

La prova integrata dimostra il deposito numerico completo con processo testimone. Il collegamento tra il processo PixInsight originale e lo stream del supervisore dovrà essere cablato nel launcher, verificato con l'ABI nativa e sottoposto a revisione. Il test include esclusivamente il registro replica. PixInsight non è stato avviato e NOISE_FLUX/3 resta aperto.
