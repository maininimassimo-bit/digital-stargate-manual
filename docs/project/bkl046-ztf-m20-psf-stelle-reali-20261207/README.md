# BKL-046 · Trasferimento della prova di ripetibilita stellare a M20 ZTF

> **Rettifica del campo osservato.** Il campione ZTF 2019 di questa analisi riguarda il campo 282, selezionato alle coordinate ICRS (269,86°, −24,78°). La posizione di M20 in SIMBAD è esterna ai ritagli verificati. Le misure si riferiscono al campo osservato. [Verifica WCS](../bkl046-ztf-field282-identity-audit-20261208/README.md)

Le cinque coppie e dieci notti M20 sono state riprodotte dalla distribuzione archivistica con il controllo di fondo del confronto originale. Sono stati applicati alle stelle i criteri PS1, di isolamento, di maschera e di saturazione definiti per Orione, senza adattarli al nuovo campo.

Il catalogo M20 ha fornito sei candidati alla selezione stellare. Quattro sono fuori dai ritagli in tutte le visite. Le stesse due stelle sono misurabili in tutte e cinque le coppie. Nessuna coppia raggiunge le 20 stelle previste per il confronto e i valori delle due sorgenti restano descrittivi. Il risultato individua un limite del campione: per verificare la trasferibilita occorrono un catalogo e immagini su una regione piu ampia con lo stesso criterio di isolamento, oppure un campo indipendente con un campione adeguato.

Riprodurre dall'archivio H/K con Python 3.12 e OPENBLAS_NUM_THREADS=1, eseguendo trasferisci.py fonti. Due esecuzioni hanno prodotto lo stesso JSON. Il codice controlla la prova di fondo M20, la provenienza del codice stellare e i byte degli ingressi tramite i lettori originali. Nessuna prova PixInsight.