# BKL-046 · Perturbazioni di registrazione osservate e recupero di flusso CFA

Il replay conserva le 619 associazioni comuni tra i residui Gaia, le pose raw di IC 1805 e le 21 stelle di verifica. Il profilo sintetico integrato sul pixel è calcolato nelle coordinate nominali dei campioni. La ricostruzione usa a turno le coordinate nominali, il residuo vettoriale archiviato con segno positivo e quello con segno opposto. Tutti e tre i casi usano gli stessi campioni validi. Il supporto di misura è comune a tutti i metodi e a entrambi i segni.

La tabella riporta il valore maggiore, sui due segni della perturbazione, del P90 dello scarto assoluto di flusso rispetto alla ricostruzione nominale. Le unità sono punti percentuali di flusso atteso. Ogni apertura comprende 84 combinazioni stella–parità.

| Raggio di apertura | Bilineare | Deposito 1 px filtrato | Deposito 0,7 px filtrato |
| --- | ---: | ---: | ---: |
| 2 pixel | 2,13 | 2,19 | 2,42 |
| 6 pixel | <0,00001 | 0,55 | 1,06 |
| 8 pixel | <0,00001 | 0,55 | 1,06 |

Al raggio 8 il massimo scarto del bilineare è comunque 0,324 punti percentuali, benché il P90 sia vicino alla precisione numerica. Le code e i risultati per segno restano nel rapporto.

I vettori osservati forniscono perturbazioni empiriche, non una misura indipendente della posizione vera. Il segnale misurato è sintetico e il confronto lascia fissa la maschera dei campioni. Restano aperti il comportamento su flussi stellari assoluti e il confronto nativo.

Per riprodurre usare Python 3.12. Passare a verifica.py cartella di uscita vuota, radice O: dei rapporti congelati, pacchetti Python e cartella delle DLL Visual C++ già presenti in PixInsight. PixInsight non viene avviato.
