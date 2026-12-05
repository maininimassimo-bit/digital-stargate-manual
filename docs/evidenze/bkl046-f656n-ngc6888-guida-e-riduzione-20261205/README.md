# BKL-046 · NGC 6888 F656N · guida e riduzione

I quattro log di guida di due visite e i cinque trailer di riduzione sono
stati associati alle stesse cinque esposizioni del [censimento DQ precedente](../bkl046-f656n-ngc6888-censimento-dq-20261205/README.md).
Due esecuzioni offline hanno prodotto lo stesso SHA-256 del rapporto,
d41aa8c1f6441e484c9f3e4b68126470db213711621b3659ebe1962ba72ea848.

| Esposizione | Modalità effettiva | RMS V2/V3 nel JIF, mas |
|---|---|---|
| ifiv01leq | FINE LOCK | 3,6 / 3,5 |
| ifiv01lmq | GYRO | non disponibile |
| ifiv01lqq | GYRO | non disponibile |
| ifiv02ifq | FINE LOCK | 2,7 / 3,1 |
| ifiv02iiq | FINE LOCK | 1,9 / 2,9 |

Entrambe le visite riportano T_GSFAIL falso. Le cinque estensioni JIF
riportano zero perdite di lock. Le due pose GYRO hanno RMS JIF con
valore sentinella. La presenza di valori non negativi nelle colonne JIT
riporta solo la copertura numerica e non qualifica la misura di guida.
Definizioni dei campi nel [manuale STScI sui log](https://hst-docs.stsci.edu/hstdhb/5-observation-logs/5-2-using-observation-logs).

L'esposizione con 100 finestre marcate dal bit DQ 4096 a 3 px è
ifiv01leq, acquisita in FINE LOCK. Le cinque consegne TRL contengono
la stessa riga di errore di lettura dell'estensione 4 durante la fase
CTE e terminano con il marcatore WF32D complete. Nessuna contiene i
marcatori AstroDrizzle, driz_cr o wf3rej cercati. Queste osservazioni
lasciano indeterminata l'origine del bit 4096 e il suo rapporto con la
riga di errore. Restano conservate tutte le esclusioni del censimento.

Due trailer consegnati dal mirror sono ciascuno più corti di un blocco
FITS rispetto alla dimensione riportata nel catalogo. Il manifesto
conserva entrambe le taglie e le impronte dei byte effettivi. Le copie
consegnate hanno superato la verifica strutturale FITS e sono state
associate tramite il marcatore di conversione univoco. La differenza
fra catalogo e mirror rimane senza attribuzione.
