# BKL-046 · Orion, confronto del residuo DECam sul cielo e sul CCD

Il residuo è la differenza tra InstCal riportato alla scala spaziale del RAW e il RAW corretto con bias e dome flat. Per ciascuna coppia di esposizioni, si confrontano due predizioni sulla stessa griglia di destinazione. La prima usa il WCS per allineare la stessa posizione sul cielo. La seconda riusa le coordinate del pixel nella stessa estensione del CCD. Le due predizioni condividono ogni punto, richiedono quattro vicini validi e applicano il taglio Gaia nelle posizioni celesti corrispondenti.

La metrica è l'errore assoluto mediano di previsione, diviso per la mediana del valore assoluto del residuo di destinazione. In ogni piega il piano e il fattore di scala del predittore vengono stimati sulle colonne di addestramento. L'errore viene misurato sulla colonna esclusa. La tabella usa la variante che richiede lo stesso amplificatore anche fra le due predizioni.

| Regione e coppia | Spostamento x/y | Sottotessere | Errore allineando il cielo | Errore allineando il CCD |
| --- | ---: | ---: | ---: | ---: |
| Centro · 2018 | −219/−221 px | 56 | 3,5% | 13,7% |
| Centro · 2019 | −224/−226 px | 56 | 4,6% | 15,9% |
| Periferia [2,0] · 2018 | −219/−221 px | 8 | 28,4% | 45,7% |
| Periferia [2,0] · 2019 | −224/−226 px | 8 | 13,2% | 13,6% |

Al centro il predittore allineato sul cielo riduce l'errore in entrambe le notti. Il risultato persiste usando tutti gli amplificatori. In periferia il vantaggio si ripete nella prima notte e diventa piccolo nella seconda. I controlli fra notti con puntamenti quasi coincidenti, inferiori a 10 px per asse, conservano errori bassi per entrambi i riferimenti. Il riscontro documenta gli errori, le correlazioni e il supporto per ogni confronto.

La prova verifica dove il residuo si ripete meglio per i due spostamenti disponibili. L'origine può includere una correzione della pipeline legata alla scena, oltre a contributi strumentali. Restano da separare stima del cielo, illuminazione e altri effetti. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare una directory scrivibile, il percorso dei pacchetti Python e l'archivio coordinatore BKL‑046 su H:. Ripetere con `--same-amp` per il confronto vincolato allo stesso amplificatore.

