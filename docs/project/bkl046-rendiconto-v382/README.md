# BKL-046 | Rendiconto v382

Il rendiconto integra cinque prove pubblicate dopo v381. Verifica 15 file remoti e i due documenti del rendiconto precedente contro le copie su H: e K:.

- **Orione.** Il confronto a parità di pixel riproduce l'aumento della correlazione a 0,05″ già osservato su N11B. L'incertezza in apertura sale in tutti i 176 casi simulati quando si include la covarianza d'uscita. Il calcolo lineare su due sorgenti e 16 configurazioni conferma l'aumento. Lo scarto massimo della stima Monte Carlo nel sottoinsieme è 8,39%.
- **M20.** Le maschere fissate da tre notti originali non cambiano l'esito di recupero in alcuna delle 120 iniezioni. La maschera ricavata dal residuo VPHAS+ e abbinata a Huber trattiene almeno il 91,18% in tutte le otto iniezioni, ma il massimo aumento del P90 di previsione del fondo raggiunge il 16,22%. Nessuna configurazione passa la verifica congiunta.

Restano aperti 25 assi scientifici in sette famiglie e 19 criteri finali dell'Owner. Queste prove non aggiungono esecuzioni native. La calibrazione fisica, la ricostruzione completa su GitHub e l'accettazione finale del file di conoscenza restano aperte.

Per ricostruire i documenti dalle fonti archiviate, usare `python -I -S -B consolida.py CARTELLA_PACCHETTO NUOVO_OUTPUT`. Le repliche hanno prodotto gli stessi byte.