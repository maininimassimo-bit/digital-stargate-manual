# BKL-046 · Errore per pixel nelle ali delle PSF WFC3

Sulle stesse 44 esposizioni e 11.604 misure delle ali di GD153 e GRW+70°5824, l'analisi confronta due endpoint. Il primo valuta il residuo per pixel con norma L2 divisa per la norma L2 dell'osservato. Il secondo valuta quanto il flusso integrato delle ali si discosta dalla misura. La sintesi usa la mediana per visita prima del confronto tra visite.

| Bersaglio | Chip | F606W, visite | L2 relativo circolare | L2 relativo ePSF standard | Visite in cui ePSF standard migliora L2 | Visite in cui migliora il flusso integrato |
|---|---:|---:|---:|---:|---:|---:|
| GD153 | 1 | 4 | 55,2% | 37,5% | 4 | 0 |
| GRW+70°5824 | 1 | 2 | 43,6% | 34,6% | 2 | 0 |
| GRW+70°5824 | 2 | 6 | 40,7% | 30,9% | 5 | 2 |

In F606W i residui positivi e negativi del modello circolare si annullano in parte nella somma. La mediana della quota annullata varia dal 78% all'89% nelle tre celle. In F438W la ePSF standard migliora il residuo L2 rispetto al modello circolare in tutte le 12 visite. Il rapporto conserva anche la griglia ellittica, la ePSF a fuoco variabile, tutte le esposizioni e i conteggi degli esiti appaiati.

L'analisi è retrospettiva e usa predizioni conservate su maschere identiche, senza rifare il fit. Verifica che gli endpoint possano dare graduatorie diverse. La norma L2 è descrittiva e non usa la covarianza dei pixel. Il controllo non fornisce un riferimento astrometrico assoluto né stima separatamente chip, fuoco ed epoca. Zero esecuzioni native e zero chiusure scientifiche.
