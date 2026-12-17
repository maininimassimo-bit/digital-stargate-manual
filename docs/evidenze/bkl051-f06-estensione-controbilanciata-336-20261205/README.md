# BKL-051 F06 · Estensione analitica a 336 pose

L'estensione aggiunge un quartetto complementare prima dei controlli
di riconnessione per ogni sessione. Conserva i 20 blocchi connessi
della variante a 288 pose e le transizioni ai loro confini. Aggiunge
48 pose, il 16,7% rispetto alla variante di riferimento. Nel modello
è stato incluso un effetto fisso dedicato per il nuovo quartetto.
I sei ordini compatibili per ciascuna sessione sono stati valutati
con aritmetica esatta.

| Sessione | Peggior rapporto finito con due esclusioni, 288 → 336 pose | Casi modello-coppia con contrasti non stimabili, 288 → 336 pose |
| --- | ---: | ---: |
| 1 | 1.155,63× → 11,82× | 21 → 1 |
| 2 | 10.585,41× → 7,42× | 9 → 1 |

Il denominatore è la varianza dello stesso contrasto e dello stesso
modello nella variante a 288 pose completa. Nella variante
selezionata per il confronto, il caso residuo per sessione si verifica
solo nel modello con indicatore del primo blocco. Non emergono casi
non stimabili con una singola risposta esclusa. Le esclusioni riguardano
risposte di blocco e assumono che l'esecuzione di tutti i blocchi sia
verificata.

Le repliche hanno SHA-256
9809b5c93d9fef2617297b08a77dac415b0fdbe55339b99674aaab1e7c2a49c8.
Non si è ancora qualificata una lista di acquisizione da 336 pose.
Resta da verificare la fattibilità temporale e ottica del disegno
con la camera e il monitor fisici, oltre alla revisione del piano.
