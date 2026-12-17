# BKL-046 — Verifica scientifica della maschera VPHAS+ complementare in M20

Le due esposizioni complementari sono NB659 `ADP.2015-05-11T10:20:39.180` e r `ADP.2015-05-11T10:20:41.167`. Il banco acquisisce solo le estensioni FITS di due CCD per immagine scientifica e per mappa di confidenza, 90.299.520 byte ricostruiti. Le quattro porzioni di confidenza già verificate coincidono byte per byte con le estensioni acquisite. Sono mantenuti lo stesso CCD nelle due bande, confidenza almeno 90 e 20 dei 25 campioni previsti per cella.

Il fit di riferimento NB659 su r dispone di 612 e 593 campioni dopo il taglio dei residui nei due CCD. Tutte le nove celle previste hanno pixel scientifici e supporto sufficienti. L’unione ha quindi 124 celle, ripartite in 39, 27, 26 e 32 per settore, e raggiunge i minimi predefiniti. Le 115 celle già valide mantengono le stime della coppia originale. Le nove nuove usano soltanto la coppia complementare.

Con la copertura finalmente qualificata, sono state valutate 72 configurazioni di maschera basate su due graduatorie, NB659 e residuo di continuo, con le stesse due posizioni del segnale sintetico e gli stessi settori di verifica. Sedici configurazioni superano insieme la tolleranza del flusso e il limite sull’errore di previsione. Tutte riguardano il segnale spostato. Per il segnale centrale il flusso conservato nelle singole coppie varia tra 53,55% e 84,52%, sotto il minimo del 90%. La maschera così definita resta non qualificata per proteggere il segnale centrale.

Il risultato riguarda una prova di recupero sintetico su dati osservati. Non costituisce una misura della risposta astrofisica assoluta di NB659 o ZTF r, né un’esecuzione PixInsight.

Riproduzione. `acquisisci.py` riceve la directory del controllo delle alternative e il runtime scientifico NumPy/Astropy. `misura.py` riceve la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti, del modello sul cielo, della prova con maschere note, delle verifiche SHASSA e VPHAS+, del controllo delle alternative, il runtime scientifico, un nuovo percorso JSON e l’impronta di `acquisizione.json`. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `b191f5410ccd189d8f1eeb0c6e1ae19e6f1ef172799f122d913946408d9d6b49`.

Based on data obtained from the ESO Science Archive Facility with DOI: [10.18727/archive/65](https://doi.org/10.18727/archive/65).
