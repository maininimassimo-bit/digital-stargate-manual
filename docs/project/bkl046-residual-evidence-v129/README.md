# BKL-046 · Trasferimento del centro tra puntamenti WFC3 spostati

Il catalogo MAST classico restituisce 24 pose F606W da 350 s di NGC104 nel programma 11444. La selezione prende le prime quattro in ordine cronologico. I quattro FLC sono verificati per identità, filtro, durata, dimensione e SHA-256. Le stesse sorgenti Gaia DR3 sono separate per ID tra ancore e verifica. Ogni metodo usa la propria traslazione mediana ricavata esclusivamente dalle ancore comuni e il confronto mantiene, per una coppia di pose e chip, solo le sorgenti misurabili da tutti e tre i metodi. [Programma STScI 11444](https://www.stsci.edu/hst-program-info/visits/?program=11444)

| Posa rispetto a iabj01yuq | Chip | Coppie comuni / sovrapposte | Spostamento mediano sul rivelatore | P90 radiale dopo traslazione, picco / 5×5 / 7×7 |
|---|---|---:|---:|---:|
| iabj01yvq | UVIS1 | 174 / 483 | 555,8 px | 0,280 / 0,207 / 0,096 px |
| iabj01yvq | UVIS2 | 148 / 396 | 552,3 px | 0,261 / 0,172 / 0,070 px |
| iabj01yxq | UVIS1 | 13 / 351 | 830,9 px | supporto insufficiente |
| iabj01yxq | UVIS2 | 9 / 309 | 821,6 px | supporto insufficiente |
| iabj01yzq | UVIS1 | 17 / 440 | 532,9 px | supporto insufficiente |
| iabj01yzq | UVIS2 | 8 / 369 | 529,0 px | supporto insufficiente |

Nei 322 casi confrontabili, gli scarti oltre 0,25 px sono 49 per il centratore al picco, 7 per la finestra 5×5 e 5 per la 7×7. Il rapporto conserva anche gli esiti prima della traslazione, i conteggi delle esclusioni e ogni ID sovrapposto. Nelle due pose con poca copertura il veto più frequente sul rilevatore è il rapporto segnale/rumore insufficiente. Le soglie rimangono quelle stabilite.

Il risultato misura il trasferimento in un puntamento spostato della stessa visita e condizionato al supporto comune. Usa finestre fissate da Gaia e sistemi di coordinate dei FLC. Non isola la distorsione strumentale, non stabilisce la fase assoluta e non qualifica il trasferimento su un'altra visita. Due esecuzioni hanno prodotto gli stessi byte. Il pacchetto su H e sul volume ospitato da K contiene anche i quattro FITS. Zero chiusure scientifiche e zero avvii PixInsight.
