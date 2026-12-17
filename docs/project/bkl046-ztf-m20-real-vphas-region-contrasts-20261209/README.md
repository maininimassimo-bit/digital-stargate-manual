# BKL-046 | Contrasti osservati M20 in regioni selezionate con VPHAS+

Le regioni si scelgono sulle 124 celle VPHAS+ qualificate, senza consultare le intensità ZTF. Il banco abbina per distanza le celle nei quartili opposti, dentro lo stesso settore e lo stesso gruppo di acquisizione. Ripete la selezione con due graduatorie, il residuo NB659 dopo la stima del continuo e la banda r. Entrambe soddisfano i minimi di coppie e copertura. Una coppia sottrae le mediane delle due celle dentro la medesima visita. Il fit del fondo esclude il settore di entrambe.

| Riferimento | Coppie | MAD mediano tra visite, grezzo → piano | Intervallo mediano tra visite, grezzo → piano | Coppie con MAD migliorato / peggiorato |
| --- | ---: | ---: | ---: | ---: |
| NB659 residuo | 27 | 0,1275 → 0,1269 DN | 0,6005 → 0,5663 DN | 16 / 11 |
| Banda r | 22 | 0,2277 → 0,1864 DN | 0,8229 → 0,8639 DN | 12 / 10 |

Il piano conserva il segno positivo del contrasto in tutte le visite per 14/27 coppie NB659 e 16/22 coppie r, gli stessi conteggi del controllo grezzo. La costante si cancella nella differenza entro la visita. La somma zero del modello conserva per costruzione la media del contrasto fra le visite. Il piano migliora alcune misure di ripetibilità e ne peggiora altre, senza validare la conservazione assoluta del flusso. Il confronto riguarda contrasti reali fra regioni, con passabande, epoche e possibili contenuti stellari diversi. Le due graduatorie e le quattro visite possono condividere supporto, quindi i conteggi sono descrittivi.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando la radice della custodia H, le directory Trasferimento, Correlati, M20-1800, M20-DQ-Sky, M20-Previsione-Cielo, M20-Protezione-Cielo, M20-Protezione-SHASSA, M20-Protezione-VPHAS, M20-Alternativi-VPHAS, M20-Alternativi-Science, M20-Modello-Differenziale, M20-Modello-Robusto, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Nessuna esecuzione nativa o chiusura scientifica.

Based on data obtained from the ESO Science Archive Facility with DOI [10.18727/archive/65](https://doi.org/10.18727/archive/65).
