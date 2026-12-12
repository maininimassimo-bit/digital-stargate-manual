# BKL-046 · IC 1805, ali stellari su supporto comune

Il replay rilegge le pose CFA e ricostruisce lo stesso confronto a raggio stellare RMS, con larghezze dei kernel fissate. Misura il flusso tra 6 e 8 pixel nativi come frazione del flusso entro 8 pixel. Il fondo si stima tra 9 e 13 pixel. Tutte le 512 misure su 32 stelle di verifica soddisfano la soglia di supporto comune del protocollo in nucleo, ala e anello di fondo.

| Stima del fondo e del flusso | Frazione mediana nell’ala, bilineare | Massimo tra gruppi del P90 dello scarto tra kernel, punti percentuali |
| --- | ---: | ---: |
| Mediana, flusso con segno | 9,804% | 0,270 |
| Piano locale, flusso con segno | 9,650% | 0,237 |
| Mediana, residui negativi azzerati | 9,851% | 0,255 |

I gruppi combinano quattro parità, due calibrazioni e due depositi filtrati confrontati con il bilineare. Le misure condividono le stesse pose e non costituiscono repliche indipendenti. Il confronto quantifica le ali nell’intervallo fissato. Oltre 8 pixel, l’incertezza del fondo, la calibrazione assoluta e la replica nativa restano da qualificare.

Due esecuzioni hanno prodotto lo stesso nuovo rapporto e riprodotto il risultato originale. Per riprodurre usare verifica.py con gli stessi argomenti del replay originale IC 1805 e un nuovo output. [Confronto dei profili interni](../cfa-profili-forma-raggio-20261203/README.md)
