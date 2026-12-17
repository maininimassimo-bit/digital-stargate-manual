# BKL-046 · GO-9433 · Contrasto con centri stimati da stelle di controllo

Le traslazioni sono ricavate senza usare la fotometria delle coppie. Il verificatore riproduce le previsioni della registrazione e la fotometria congelata, quindi confronta tre soluzioni. La prima usa la registrazione globale archiviata. La seconda esclude dalla stima globale le componenti di tutte le coppie e i controlli circostanti. La terza usa i 24 controlli più vicini fra quelli ammessi. Per tutti i fit si mantengono il supporto comune originale con DQ zero, la posa corta, la PAM e la stessa ePSF. Entrambi i centri della posa lunga ricevono la stessa traslazione prevista.

| Coorte | P90 assoluto, globale archiviata | Globale con esclusioni | Locale a 24 controlli |
| --- | ---: | ---: | ---: |
| 15 misure di quattro coppie con saturazione full well | 11,32% | 11,39% | 12,18% |
| 48 misure di confronto | 9,05% | 9,06% | 8,61% |

Tutti i 63 fit conservano una misura. La stima locale riduce lo scarto assoluto in 9 delle 15 misure sature. Le misure entro il 10% passano da 10 a 11, mentre il percentile superiore peggiora. Nelle misure di confronto restano 44 su 48 entro il 10%. La traslazione locale non dà un miglioramento coerente sulle coppie sature. Il protocollo conserva quindi la stima globale per il confronto e riporta il risultato come sensibilità, senza scegliere singolarmente la soluzione che più si avvicina alla posa corta.

Le pose lunghe possono condividere la stessa posa corta. Il rapporto conserva anche le mediane per coppia e non attesta un flusso assoluto o la completezza. Nessuna prova nativa e nessuna chiusura scientifica. [Registrazione locale sulle stelle di controllo](../bkl046-go9433-registrazione-locale-20261203/README.md)

Riproduzione con verifica.py, archivio H:, dipendenze Python, motore ePSF fissato, directory scratch locale, protocollo.json e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256.
