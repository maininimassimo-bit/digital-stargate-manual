# BKL-046 — Recupero DECam a parità di flusso iniettato

Il test usa gli stessi pixel e le stesse fasi subpixel di v300. Prima del confronto sono state riprodotte esattamente tutte le 192 iniezioni native, comprese le esclusioni. La nuova griglia comprende 1.250, 1.500, 1.800, 10.000 e 250.000 unità strumentali d'apertura, due profili gaussiani e tre modelli di fondo. Per livello e profilo, 48 posizioni su 48 sono valide in M83 e 47 su 48 in NGC 1365.

| Fondo costante a 1.500 unità, due profili | M83 | NGC 1365 |
| --- | ---: | ---: |
| Errore assoluto mediano di flusso | 10,70–10,71% | 7,93–7,98% |
| P90 assoluto di flusso | 21,07–21,32% | 17,64–17,86% |
| Massima variazione artificiale del contrasto | 0,723–0,724 mag | 0,397–0,398 mag |

Con fondo costante, a 250.000 unità l'errore mediano resta sotto lo 0,23% in entrambi i campi. Il divario si riduce quando si pareggia il flusso, ma M83 conserva maggiore instabilità ai livelli più deboli. Le pose restano diverse (45 s in M83, 55 s in NGC 1365), così come i pixel e i contesti locali. Il test non rende equivalenti i campi e non attribuisce una causa esclusiva alle misure delle stelle reali. Replica identica byte per byte.
