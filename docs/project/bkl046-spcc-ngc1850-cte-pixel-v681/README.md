# BKL-046 · NGC 1850 · Prova Y-CTE sui tre RAW del 2010

Il nucleo calwf3 verificato in v679 è stato applicato alle colonne realmente osservate nelle tre pose del 2010, con i riferimenti CRDS fissati in v680. Nella stella Gaia DR3 4661271076597871488, la più debole del campione, la correzione locale nel raggio di 3 pixel aumenta il segnale di **0,82–1,86% in F656N**, **1,49–1,70% in F502N** e **2,20–2,60% in F673N**. Lo scarto rispetto alla previsione Gaia XP rimane positivo in tutti i casi.

| Rapporto della stella più debole | Raggio | Residuo v669 | Residuo dopo trasferimento dell'effetto Y-CTE |
| --- | ---: | ---: | ---: |
| F502N/F656N | 3 px | +17,39% | +17,01% – +18,41% |
| F673N/F656N | 3 px | +11,94% | +12,61% – +13,91% |
| F502N/F656N | 5 px | +17,54% | +15,53% – +18,27% |
| F673N/F656N | 5 px | +5,91% | +7,02% – +9,92% |

## Metodo e limiti

Per ogni posa sono state elaborate 57 colonne comprendenti aperture e anelli. Le finestre misurate sono rimaste invarianti. Il resto della colonna è stato ricostruito in quattro modi, usando ciascuno dei due bias reali v674 oppure un livello costante di 0 o 12 e⁻. I bias reali forniscono anche due stime del livello elettronico residuo dopo sottrazione della BIAC, +0,243 e −0,236 DN. Ogni riempimento è stato provato con tre parametri di mitigazione del rumore, 3,08, 3,25 e 7,014 e⁻. I valori rappresentano rispettivamente la lettura nominale dell'amplificatore, la tabella e il controllo del 2015. Nessun parametro di rumore è stato stimato da un FLC originale del 2010, che non è disponibile.

Il confronto rilegge le posizioni Gaia, usa le maschere DQ v667 e riproduce le aperture FLT prima di calcolare l'aggiunta del nucleo e la sostituzione del dark. Il rapporto fotometrico v669 è aggiornato con il rapporto delle due correzioni di segnale d'apertura. Questo trasferimento è una stima differenziale, con la fotometria v669 come riferimento. Gli intervalli descrivono le combinazioni provate. Non sono intervalli di confidenza, non comprendono la CTE seriale e non rappresentano una calibrazione ufficiale del subarray.

I risultati escludono una spiegazione sufficiente dei residui con il solo effetto modellato in queste condizioni. Restano da verificare gli altri contributi alla discrepanza fra osservazione WFC3 e sintesi Gaia XP, inclusa la risposta effettiva nella banda stretta. Nessun FITS originale è stato modificato e nessun criterio scientifico è stato chiuso.

## Riproduzione

Eseguire verifica.py con radice delle evidenze, cartella locale delle DLL v678/v679 e percorso delle dipendenze Python. Lo script controlla gli hash degli input, rilegge i FITS e produce il JSON con le 36 esecuzioni del nucleo e tutti i rapporti. Due esecuzioni su DSG-Shared hanno restituito il medesimo riscontro. Gli input e il rapporto sono custoditi su H.

[Controllo su dati MAST del 2015](../bkl046-spcc-ngc1850-controllo-cte-v679/) · [Riferimenti CRDS e sensitività del ritaglio](../bkl046-spcc-ngc1850-limiti-colonna-v680/) · [Limiti del modello a livello di pixel](https://hst-docs.stsci.edu/wfc3dhb/chapter-6-wfc3-uvis-charge-transfer-efficiency-cte/6-4-the-pixel-based-model)
