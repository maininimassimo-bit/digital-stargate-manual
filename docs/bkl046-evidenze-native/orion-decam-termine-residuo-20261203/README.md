# BKL-046 · Orion, gradiente residuo dopo la stima del guadagno locale

La scala fra RAW corretto con bias e dome flat e InstCal è stimata separatamente per amplificatore dalle differenze a due pixel nei rettangoli di controllo. Sono esclusi i rettangoli che intersecano il campo in cui si misura il gradiente. Il codice divide i rettangoli in stima e verifica, usa le code di contrasto valide e controlla i rapporti su 150 rettangoli separati accettati. Lo scarto assoluto dalla scala stimata ha P95 del 3,43% al centro e del 2,63% in periferia. I massimi sono 5,82% e 6,48%.

Dopo la conversione di InstCal alla scala del RAW, si misura la differenza puntuale sui 402 campioni centrali e 203 periferici già verificati. Il codice ricontrolla conteggi e mediane del RAW calibrato e di InstCal. Le direzioni sono stimate sulle 16 e 8 sottotessere, con quattro esposizioni in due notti.

| Regione | Scarto di direzione dopo aver uniformato la scala | Ampiezza del gradiente della differenza, rispetto al RAW calibrato |
| --- | ---: | ---: |
| Centro, N5 | 164,1–166,7° | 4,34–4,59 volte |
| Periferia [2,0], N17 | 22,8–26,6° | 0,54–0,57 volte |

Il cambio centrale resta anche misurando separatamente gli amplificatori con supporto sufficiente. Il test esclude che una sola scala positiva costante per amplificatore spieghi l'inversione. Il termine differenza riassume i contributi non replicati nei dati di prova. Restano da distinguere correzioni additive, variazioni spaziali della risposta e gli stadi che le introducono. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare una directory scrivibile per il riscontro, la directory dei pacchetti Python e l'archivio coordinatore BKL‑046 su H:. Il codice fissa le impronte del confronto precedente e dei master.

