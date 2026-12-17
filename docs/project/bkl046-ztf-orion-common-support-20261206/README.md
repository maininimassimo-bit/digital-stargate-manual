# BKL-046 · Orion su stelle comuni a quattro notti ZTF

Il confronto ricalcola il P90 dei residui sui soli identificativi Gaia presenti nella porzione di verifica di entrambe le coppie Orion. Le due metà contano rispettivamente 57 e 47 stelle. Le scale fotometriche restano quelle stimate sui settori di addestramento delle singole coppie. Il verificatore riproduce prima i P90 originali sul supporto completo.

| Metrica | Miglioramenti rispetto a nessun filtro | Miglioramenti rispetto al kernel nominale |
| --- | ---: | ---: |
| Momento PSF | 4 su 4 | 4 su 4 |
| Flusso a raggio 3 px | 0 su 4 | 1 su 4 |
| Flusso a raggio 7 px | 3 su 4 | 1 su 4 |

La riduzione del P90 dei momenti rispetto a nessun filtro va da 0,00694 a 0,52217 arcsec². La risposta fotometrica dipende dal raggio. I quattro esiti rappresentano due coppie di notti e due metà spaziali sullo stesso campo. Il rapporto conserva i due rifiuti M20 del protocollo con kernel compatto. La prova nativa PixInsight e i criteri di accettazione scientifica restano aperti.

Riproduzione con Python 3.12. Eseguire `verifica.py` passando il `riscontro.json` del dossier `BKL046-MARS-ZTF-notti-indipendenti-20261206` e un nuovo percorso di uscita. Entrambe le esecuzioni hanno prodotto SHA-256 `748c95d25bdcc44db39c4f2dcb906e292abcca5cdcfdc9638ed9496f0b52405b`.