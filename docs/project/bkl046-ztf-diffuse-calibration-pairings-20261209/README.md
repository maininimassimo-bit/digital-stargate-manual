# BKL-046 — Sensibilità agli abbinamenti delle visite ZTF di Orione

Il test mantiene fisse le quattro visite archiviate, le 999 celle in coordinate del rivelatore, le due basi di illuminazione e le 16 sostituzioni comuni di bias e flat. Esamina tutti e tre gli abbinamenti disgiunti delle quattro visite. Ciascuna differenza ha verso cronologico. Per ogni abbinamento prova entrambi gli ordini di assegnazione dei due residui ai livelli imposti. Le misure del caso cronologico, incluse tutte le sostituzioni, riproducono il riscontro precedente con tolleranza assoluta 10⁻¹⁰.

| Coppie di visite | Intervallo P90 del cambiamento / P90 originale | Combinazioni oltre il 10% |
| --- | ---: | ---: |
| 4 settembre – 25 novembre 2018 | 9,71–16,74% | 14/16 |
| 28 dicembre 2018 – 7 gennaio 2019 | 52,61–56,17% | 16/16 |
| 4 settembre – 28 dicembre 2018 | 15,42–19,48% | 16/16 |
| 25 novembre 2018 – 7 gennaio 2019 | 7,52–48,05% | 15/16 |
| 4 settembre 2018 – 7 gennaio 2019 | 6,25–13,41% | 10/16 |
| 25 novembre – 28 dicembre 2018 | 35,15–55,24% | 16/16 |

Il limite del 10% viene superato in 87/96 confronti e in almeno dieci sostituzioni per ciascuna coppia. Il risultato circoscrive la sensibilità sul supporto fissato. Le coppie alternative riusano le stesse quattro visite, quindi i 96 confronti sono dipendenti. Il rapporto tra percentili misura la dimensione della variazione e non la frazione di varianza spiegata.

Per i residui originali, l’illuminazione differenziata migliora la previsione del contributo iniettato in due settori su quattro con l’ordine cronologico iniziale e in uno soltanto invertendo l’assegnazione ai livelli. Sugli altri due abbinamenti migliora in due o tre settori, a seconda dell’ordine. La modellazione delle alternative usa l’immagine processata come approssimazione dello stadio ad alta frequenza. La separazione della covarianza strumentale richiede bias e flat indipendenti e il controllo nativo.

Per riprodurre, eseguire `abbina.py` passando la radice dell’archivio H:, le directory della prova Orione/M20, della prova Cigno e della calibrazione Orione, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. Due esecuzioni hanno prodotto gli stessi byte. Nessun avvio di PixInsight o chiusura scientifica.
