# BKL-046 · Provenienza delle impronte della matrice

L’esportatore originale ha rigenerato byte per byte il TSV GitHub al commit `c30db964d755d69e42f7a6af19bdd7b7922af30f`, partendo da due copie del tracciato basato sul registro v45. Le 4.920 impronte coincidono con la colonna di baseline del rendiconto v600 conservato su H:. Questo raccordo identifica la provenienza di tutte le 77 impronte che differivano dal registro v22. Nella colonna della proiezione v600, 74 delle 77 conservano la baseline e 3 presentano un’attestazione documentale. Nell’intero rendiconto le differenze documentali della proiezione sono 239.

Il controllo confronta le impronte registrate. Il ricalcolo a partire dalle righe integrali della matrice v45 resta da verificare. Le chiusure scientifiche restano aperte.

Per riprodurre, eseguire `verifica.py` con il tracciato originale, il rendiconto CSV v600, il TSV GitHub e il precedente `riscontro-impronte.json`. Tenere `export_trace.py` accanto al verificatore.