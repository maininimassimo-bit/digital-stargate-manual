# Trasferibilità storica dei modi spaziali BKL-051 F06

Il test rilegge gli stessi 16 flat e 20 dark del controllo precedente e riproduce i relativi risultati. Per ciascuno dei quattro filtri rimuove la media delle 16 tessere dalla variazione misurata e la scompone in medie di riga, medie di colonna e interazione residua. Il profilo di una coppia viene usato come previsione per l'altra senza aggiustamenti sulla coppia di verifica. I 120 abbinamenti per filtro non condividono dark fra le due coppie, ma riusano lo stesso archivio.

| Filtro | Righe | Colonne | Righe + colonne | Interazione | Profilo centrato completo |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blu | 48/120 | 0/120 | 14/120 | 0/120 | 2/120 |
| Green | 0/120 | 0/120 | 0/120 | 0/120 | 0/120 |
| L-Pro | 0/120 | 0/120 | 0/120 | 0/120 | 0/120 |
| Red | 3/120 | 10/120 | 2/120 | 0/120 | 2/120 |

La tabella conta le assegnazioni in cui il profilo parziale riduce l'errore RMS contro la previsione senza variazione spaziale in entrambe le direzioni. Nell'assegnazione nominale soltanto le medie di riga del Blu migliorano entrambe le direzioni, di 2,84 e 4,30 ppm. Il risultato suggerisce una componente spaziale da misurare nel futuro esperimento con monitor, senza attribuirne l'origine al pannello o alla camera. Le assegnazioni non sono repliche indipendenti e questo controllo non qualifica una correzione di produzione.

Per riprodurre usare i dossier F06 di settembre sullo storage. Passare a modi.py la radice e un file di uscita nuovo. Due esecuzioni hanno prodotto lo stesso SHA-256 26390fdd936aeecbb6c2d5bb02164cd4c54f172111905172832a3efe9b146cba.
