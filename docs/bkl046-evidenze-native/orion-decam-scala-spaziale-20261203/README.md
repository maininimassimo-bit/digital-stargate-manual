# BKL-046 · Orion, modello spaziale del rapporto RAW–InstCal

Si confrontano due modelli del fattore di scala per ciascun amplificatore. Il primo è costante. Il secondo è un piano sul logaritmo della scala, quindi resta positivo e può variare in entrambe le direzioni del CCD. Le pendenze sono dedotte dalle differenze a due pixel nei rettangoli di stima già fissati. La verifica usa 150 rettangoli separati, esclusi dal fit e disgiunti dalle zone in cui si misura il gradiente. I conteggi e le mediane RAW e InstCal delle sottotessere riproducono il confronto precedente.

| Regione | P95 errore di scala, costante | P95 errore di scala, spaziale | Scarto angolare residuo con la scala spaziale |
| --- | ---: | ---: | ---: |
| Centro, N5 | 3,43% | 3,48% | 163,9–166,8° |
| Periferia [2,0], N17 | 2,63% | 2,64% | 24,7–28,6° |

Il modello spaziale non migliora l'errore nei rettangoli esclusi. Applicato su Orion, lascia un gradiente della differenza pari a 4,37–4,70 volte quello RAW centrale e a 0,55–0,59 volte quello periferico. Per ogni amplificatore il test allarga il modello alla massima deviazione osservata nei rettangoli esclusi, prendendo la maggiore tra modello costante e spaziale. Anche con questo intervallo di scale, gli intervalli del livello additivo comune non si intersecano nelle sottotessere, nemmeno nelle porzioni di singolo amplificatore con supporto sufficiente.

Il risultato riguarda una risposta spaziale log-lineare e un singolo livello additivo compatibile con l'intervallo provato. Restano aperti modelli più complessi e l'attribuzione agli stadi della pipeline, compresi illuminazione e cielo. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare una directory scrivibile per il nuovo riscontro, la directory dei pacchetti Python e l'archivio coordinatore BKL‑046 su H:. Il codice fissa le impronte del confronto precedente e dei master.

