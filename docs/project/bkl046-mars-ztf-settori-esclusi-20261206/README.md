# Ripetibilità ZTF per settore escluso

Per ciascuna delle tre notti di controllo per campo, il modello stima uno spostamento mediano e un fattore di flusso mediano usando esclusivamente le stelle degli altri settori. Ogni stella entra una sola volta nella verifica della propria epoca. Il calcolo viene ripetuto sulle sole sorgenti Gaia misurate in tutte e tre le notti per controllare l'effetto del campione variabile.

| Campo | Stelle comuni | Settori verificati per notte | P95 registrazione, pixel | P90 flusso, raggio 3 px | P90 flusso, raggio 7 px |
| --- | ---: | ---: | ---: | ---: | ---: |
| Orion | 131 | 16 | 0,617–0,651 | 1,71–3,46% | 1,13–1,67% |
| M20 | 16 | 4 | 0,534–0,561 | 2,01–5,20% | 2,81–3,49% |

Gli intervalli sono minimi e massimi fra notti sul campione comune. Dieci settori Orion e due M20 hanno almeno cinque stelle comuni di verifica in ciascuna notte. Nel singolo settore Orion con il P90 peggiore e almeno cinque stelle, a raggio 7 px si arriva al 6,30%, a fronte dell'1,67% aggregato della medesima notte. Nel campione M20 completo il settore peggiore raggiunge il 6,74%, e le due sorgenti aggiuntive rispetto al campione comune cambiano la copertura dei settori valutabili.

Il rapporto è esplorativo e non stima intervalli di confidenza. Le tre notti di verifica condividono lo stesso frame di riferimento per campo. Le epoche M20 mantengono il ruolo di controllo geometrico negativo. Il risultato non costituisce una soglia di accettazione o una prova nativa PixInsight/MARS.

Per riprodurre usare Python 3.12.14 e NumPy 2.3.5. Passare a settori.py il file ripetibilita.json del dossier epoche ZTF e un percorso di uscita nuovo. Due esecuzioni hanno prodotto lo stesso SHA-256 188118a638bcf6fca811139c503d4d78db3971ee93c233996dcf2d048f30cdb7.
