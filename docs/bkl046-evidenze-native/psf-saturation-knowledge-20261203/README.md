# BKL-046 · Aggiornamento di conoscenza su PSF, maschere DQ e saturazione

Questo incremento si collega alla conoscenza v1.146 e alla matrice v697. Le impronte dei nove rapporti sono state confrontate tra H: e la PR #659. Il manifest conserva il commit esatto esaminato e i quattro riferimenti ai criteri aperti.

| Evidenza | Risultato da conservare | Limite |
| --- | --- | --- |
| Selezione PSF su NGC 6341 | Il residuo aiuta nel campione misurato con sagoma locale. Con 247 rifiuti, il segno del vantaggio a livello di coorte resta indeterminato. | Mancano misure per i casi rifiutati e una stima della completezza del campo. |
| Fit ePSF con DQ 4096 | A NGC 6341 si ottengono 98/99 misure. Su GO-9433 NGC 104 si ottengono 36/36 misure e 35/36 sono entro il 10% dalla posa corta. | È ripetibilità tra esposizioni. I nuclei con flag di saturazione sono esclusi. |
| Fit delle ali con saturazione full well | Su GO-9433 il P90 dello scarto è 15,27% e 20,53% a centro fisso, contro 1,68% e 1,78% per la misura della scia sulle stesse stelle. Escludere le colonne sature aumenta il P90. | È una coorte con scia di carica misurabile. Restano aperti saturazione A/D, flusso assoluto e altri domini. |

Il bit DQ 4096 va distinto dai flag di saturazione. Gli esiti occupano ruoli diversi nella matrice e non vanno aggregati in un tasso unico. Nessuna prova PixInsight è stata eseguita per questi rapporti. Tutti i criteri collegati restano aperti. [Definizioni DQ ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions)
