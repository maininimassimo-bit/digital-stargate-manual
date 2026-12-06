# BKL-046 · Sensibilità ai settori del confronto fotometrico M20

Il confronto usa le sorgenti presenti nel controllo di apertura e fuori dal sottocampione protetto in entrambe le immagini. Ogni settore occupato viene escluso a turno. La scala si ricalcola sui settori di parità opposta alla metà usata per la misura. Il protocollo e il rapporto sorgente sono fissati per SHA-256.

La quantità misurata è il P90 del residuo assoluto con la scala stimata meno il P90 con lo zero point FITS, in magnitudini. Un valore negativo indica una riduzione del residuo.

| Coppia ZTF | Stelle | Settori | Intervallo Δ P90, metà 0 | Intervallo Δ P90, metà 1 |
| --- | ---: | ---: | ---: | ---: |
| 2018-06-19 / 2018-06-22 | 39 | 10 | −0,00169 a +0,00331 | +0,00098 a +0,01462 |
| 2018-07-08 / 2018-07-09 | 50 | 11 | −0,02576 a −0,02086 | −0,02157 a −0,00426 |

Nella prima coppia una delle 20 combinazioni settore-metà inverte il segno osservato sul campione completo. Nella seconda il miglioramento si mantiene in tutte le 22 combinazioni. Tutte le metà mantengono almeno cinque sorgenti per l'addestramento della scala e cinque per la verifica. Si tratta di una verifica offline sulle stesse esposizioni. La validazione su notti indipendenti e il confronto con PixInsight restano aperti.

Riproduzione con Python 3.12. Eseguire `verifica.py` passando il `riscontro.json` del dossier `BKL046-MARS-ZTF-M20-cataloghi-PSF-20261206` e un nuovo percorso di uscita. Le due esecuzioni hanno prodotto SHA-256 `6765155a948ac775baf0c30cec77732db1d9d344a3751c9abf241a03beeab30b`.