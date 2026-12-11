# BKL-046 · Fondo affine robusto sulla singola esposizione ZTF

Il confronto usa le iniezioni pixel e i supporti DQ congelati di Orione, M20 e Cigno. La stima affine robusta usa solo le intensità della notte misurata sul supporto comune. Applica la perdita Huber con soglia 1,345 volte la scala robusta dei residui iniziali, stimata separatamente prima e dopo l'iniezione. Sono conservati i risultati del piano affine ordinario e della maschera ricavata dalle altre notti. I controlli verificano che aggiungere un piano noto non cambi i residui robusti e che il fit non assorba il forte outlier sintetico.

La tabella riporta il flusso conservato per il filamento con sigma trasversale di 160 px nei quattro casi indicati, su quattro notti per campo.

| Campo, posizione e picco | Affine ordinario | Affine Huber | Maschera da altre notti |
| --- | ---: | ---: | ---: |
| M20, centro, 4 DN | 18,53–18,67% | 19,19–19,89% | 18,53–18,67% |
| Orione, bordo, 4 DN | 94,88–94,90% | 91,08–93,50% | 78,22–91,74% |
| Cigno, bordo, 4 DN | 77,47–77,52% | 77,13–77,57% | 66,10–77,45% |
| Cigno, centro, 16 DN | 85,73–85,74% | 90,23–90,83% | 96,93–98,29% |

In tutti i 112 casi con apertura misurabile è disponibile un risultato robusto. Nel controllo con iniezione solo nelle altre notti, il residuo Huber della notte misurata è identico al proprio controllo, come atteso dalla dipendenza dalla singola esposizione. La forte attenuazione in M20 rimane. Il miglioramento rispetto alla maschera al bordo non implica un miglioramento rispetto al piano ordinario. La prova usa morfologie iniettate su tre coorti dello stesso archivio. Restano aperti la generalizzazione a morfologie osservate e il confronto con processi nativi.

Riproduzione con Python 3.12. Passare a `fondo-robusto.py` le directory delle acquisizioni originali, del banco fondo-guadagno, del runtime, delle iniezioni pixel, della maschera, del campo Cigno e del controllo sulle altre notti, seguite da un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 d51e239fc3301622d54a96d28543d7ad2c6f70ecdcf8d2ba5da6025dfb449de6. PixInsight è rimasto chiuso.
