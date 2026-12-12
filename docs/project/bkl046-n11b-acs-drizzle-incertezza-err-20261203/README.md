# BKL-046 · N11B ACS · Propagazione degli ERR nelle pose F660N

Il controllo usa la sorgente con il cambio di segno e quella con copertura completa come confronto. Per ciascuna usa quattro geometrie Square e le quattro esposizioni F660N archiviate. Riproduce le frazioni delle pose singole sul supporto comune. Propaga 256 realizzazioni di rumore a partire dagli ERR del rivelatore, a centro, supporto DQ, geometria e modello del fondo fissati. La metrica rimane la frazione di flusso entro 0,10″ rispetto al riferimento di 0,25″.

| Sorgente e visita | Differenza osservata fra le due pose | Deviazione standard condizionale da ERR propagato |
| --- | ---: | ---: |
| 4662155977299073920, visita 01 | 11,97–13,30 pp | 5,07–5,29 pp |
| 4662155977299073920, visita 02 | 5,63–7,36 pp | 6,14–6,38 pp |
| 4662155977262805504, visita 01 | 1,21–1,48 pp | 0,64–0,68 pp |
| 4662155977262805504, visita 02 | 0,04–0,20 pp | 0,66–0,68 pp |

Sulla sorgente con inversione di segno, l'ipotesi di indipendenza dei pixel di output sottostima la deviazione standard di un fattore da 1,11 a 1,42 nelle singole pose. Tenendo conto della covarianza generata dal drizzle, la differenza osservata nella visita 01 resta 2,36–2,51 volte la scala condizionale. Nella visita 02 è comparabile a tale scala.

Il modello assume rumore indipendente in ingresso secondo ERR e non propaga l'incertezza del centro, della PSF, della calibrazione o del fondo reale. I rapporti osservati non sono z-score né una significatività. Le geometrie condividono le esposizioni e i semi delle prove. Nessuna prova PixInsight e nessuna chiusura scientifica. [Controllo per singola esposizione](../bkl046-n11b-acs-drizzle-singole-pose-20261203/README.md)

Riproduzione con verifica.py, archivio H:, dipendenze Python, motore drizzle fissato, scratch locale, protocollo.json e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256.
