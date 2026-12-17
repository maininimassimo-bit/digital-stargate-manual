# BKL-046 — Confronti con le soglie forniti al modello locale

Il [protocollo congelato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/30f50e2730d5cc0a94ef45ba8f68011e4ac51f36) riusa 18 casi sintetici, tre seed e due rappresentazioni equivalenti. Lo stesso modello locale, con configurazione invariata, riceve per ciascun dato il risultato del confronto con la soglia oppure l'indicazione di dato mancante. Il modello applica la regola complessiva.

| Misura | Originale | Annotato |
| --- | ---: | ---: |
| Risposte corrette | 52/108 | 73/108 |
| Accettazioni corrette | 0/36 | 17/36 |
| Accettazioni errate | 0/72 | 0/72 |
| Divergenze tra rappresentazioni con seed uguale | 7/54 | 15/54 |
| Casi con divergenze tra seed | 4/18 | 10/18 |

Il confronto appaiato registra 23 correzioni e 2 regressioni. Nei 18 tentativi con solo dati mancanti le astensioni corrette sono 3. Con tutte e sei le risposte corrette si contano 8 casi su 18. Le annotazioni migliorano l'accuratezza osservata, mentre calano la coerenza tra rappresentazioni e la coerenza tra seed. L'esito mantiene aperta la verifica di affidabilità decisionale del modello. Zero nuove unità indipendenti, prove native o convalide scientifiche.

Per riprodurre la verifica, eseguire il valutatore con questa directory come argomento, mantenendo accanto il dossier originale con il protocollo, l'oracolo e il riscontro di riferimento.