# BKL-046 | Trasferimento dello zero differenziale fra Cigno e Orione

Per ciascuna larghezza della PSF stimiamo la correzione scalare in un campo e la applichiamo all'altro, conservando lo zero nominale del bersaglio e i fit archiviati. La correzione è la mediana delle quattro visite donatrici. Ogni visita contribuisce con la mediana delle quattro divisioni spaziali, ricavata dagli spostamenti fotometrici congelati sulle stelle isolate. Gli identificativi registrati nelle due serie sono disgiunti. I confronti sono appaiati per oggetto e aggregati per visita.

| Campo bersaglio | Larghezza | Minore scarto totale delle coppie rispetto allo zero comune della stessa larghezza | Minore scarto rispetto alla PSF nominale |
| --- | ---: | ---: | ---: |
| Cigno | 0,90 | 4/4 visite | 4/4 visite |
| Orione | 0,90 | 4/4 visite | 1/4 visite |
| Cigno | 1,10 | 1/4 visite | 0/4 visite |
| Orione | 1,10 | 4/4 visite | 1/4 visite e 1 parità |

Nel Cigno a 0,90 la mediana appaiata migliora di 0,0165–0,0295 mag rispetto alla PSF nominale. In Orione varia da un miglioramento di 0,0025 mag a un peggioramento di 0,0097 mag. Le stelle isolate di verifica migliorano rispetto allo zero comune in tutte le visite e a entrambe le larghezze in entrambi i campi. Un miglioramento sui controlli isolati può quindi coesistere con un peggioramento sulle coppie.

Orione ha una sola coppia sotto 3″ e resta sotto il minimo di tre per fascia. Le osservazioni ripetono gli stessi oggetti e questa analisi descrittiva riutilizza misure già esaminate. Restano aperte la qualificazione su un campione esterno con numerosità adeguata, l'accuratezza assoluta e la conferma nativa in PixInsight.

Riproduzione con `python -I -S -B misura.py cigno.json orione.json esito.json`. Il programma verifica le impronte delle due sorgenti e in archivio sono incluse entrambe. Tre esecuzioni hanno prodotto lo stesso JSON. [Fonte Cigno](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/45ddb42cbd7c3d5b838afc3f85ca8c71685100a9) · [Fonte Orione](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/4b439d6e74ed96eb0dc07a5c159536dd80ed51e6)
