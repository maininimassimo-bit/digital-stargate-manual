# 30 Dor A826 · Profilo OH nelle tabelle di pixel prima della sottrazione del cielo

Sono state verificate le impronte delle tabelle di pixel reali per gli IFU 22 e 24. Scienza e cielo sono appaiati per identità di pixel sul rivelatore, con la stessa banda spettrale in entrambe le tabelle, maschere DQ valide e varianze finite. Per ciascuna slice l'indice a 6568,780 Å usa la mediana nel nucleo ±0,625 Å e sottrae la media delle mediane laterali da 1,25 a 2,50 Å. Ogni banda richiede almeno otto campioni comuni. I conteggi sono divisi per i tempi di esposizione letti negli header.

| IFU e posa | Slice confrontabili | Differenza mediana scienza − cielo al centro, conteggi/s | Controlli a −8 e +8 Å, conteggi/s |
| --- | ---: | ---: | ---: |
| IFU 22, posa 1 | 47 | +22,608 | −0,008 e −0,017 |
| IFU 22, posa 2 | 45 | +22,433 | −0,011 e −0,015 |
| IFU 24, posa 1 | 48 | +22,617 | −0,054 e −0,006 |

Il segnale centrale già osservato nei grezzi persiste dopo la calibrazione di base, anche sul supporto di rivelatore comune. La misura riguarda conteggi prima della calibrazione di flusso e della sottrazione del cielo, su campi celesti diversi. Il contributo al cubo ESO e l'attribuzione al doppietto OH o a emissione della sorgente richiedono ancora i prodotti rigenerati e la verifica sulla griglia celeste. Due esecuzioni per l'IFU 22 hanno prodotto lo stesso rapporto con SHA-256 c35daefd7e89c0cd3b21ecc5f3ba7f04f52146bc2f765f315f3724c15852d6ad.

[Confronto appaiato sulle pose grezze](../bkl046-30dor-a826-oh-cielo-lampada-scienza-20261204/README.md)
## Supporto comune alle prime due pose

La misura appaiata fra ciascuna posa e il cielo è estesa a un'intersezione unica dei campioni validi in cielo, posa 1 e posa 2. Ogni campione appartiene alla stessa banda in tutte e tre le tabelle. L'indice viene ricalcolato su questo insieme e l'effetto tra le pose si misura sulle differenze per slice. Per l'IFU 22 ci sono 44 slice comuni al centro, tutte positive rispetto al cielo in entrambe le pose. Le mediane sono +23,044 e +22,508 conteggi/s e la mediana delle differenze appaiate posa 2 meno posa 1 è +0,772 conteggi/s. Le due statistiche descrivono campioni, senza stimare un effetto causale o un residuo calibrato sul cubo.

Il rapporto sintetico fissa le impronte delle singole misure e conserva separatamente la distribuzione per slice e le mediane per rivelatore. L'estensione ai rimanenti IFU è in elaborazione.