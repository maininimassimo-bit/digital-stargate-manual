# IC 1805 · Trasferimento fotometrico delle correzioni Gaia su mosaici RGGB

Il confronto rilegge le pose Canon calibrate e riproduce byte per byte il rapporto di partenza. Dei 319 abbinamenti con entrambe le correzioni Gaia, 206 appartengono alle stelle escluse dall'adattamento del precedente esperimento fotometrico. Tra le 32 stelle di verifica, 19 non hanno pose corrette in entrambe le metà. Il supporto richiesto resta comune a geometria nominale, correzione dalle pose passate e correzione dalle altre celle della stessa posa, per entrambi i metodi. Risultano utilizzabili 8 stelle in rosso, 11 in verde e 8 in blu, in ciascuna calibrazione.

| Canale | CFA o debayer con P90 di disaccordo fra metà minore | Massimo P90 della variazione di flusso medio dopo correzione |
| --- | --- | ---: |
| R | CFA diretto in 5 su 6 configurazioni | 0,358% |
| G | CFA diretto in 6 su 6 | 0,209% |
| B | Debayer anticipato in 6 su 6 | 0,196% |

In rosso, l'unica inversione riguarda la calibrazione B con la correzione storica e vale circa 0,0014 punti percentuali. La preferenza sul campione comune è descrittiva. Il P90 della variazione di flusso quantifica l'effetto sulle pose reali, senza stabilire il flusso assoluto o la calibrazione finale. Il rapporto conserva separatamente le esclusioni e le tre geometrie.

Per riprodurre, passare a trasferisci.py la radice delle fonti congelate, la directory dei pacchetti Python, la directory delle DLL del runtime Visual C++ già installato e la directory di lavoro. I confronti sono offline a scala comune. Restano aperti la verifica PixInsight nativa e il trasferimento ad altre sequenze RGGB.
