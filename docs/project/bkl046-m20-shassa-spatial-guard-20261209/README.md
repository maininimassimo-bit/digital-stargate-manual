# BKL-046 — verifica della morfologia Hα con separazione spaziale

Si riproducono tutti i controlli VPHAS+/SHASSA precedenti sulla Trifida e si mantengono fisse le celle di verifica. Per ogni coppia di CCD e quadrante escluso, si rimuovono dalla stima le celle a distanza di Chebyshev non superiore a 1, 2 o 3 pixel nativi SHASSA da una cella di verifica. Si mantengono almeno 16 celle per la stima e 6 per la verifica. Si misura l'errore del modello piano+r con e senza il termine SHASSA. [Protocollo e risultati senza separazione](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/6fe2a741ed137b6466f5249735ffef590268b3cb)

| Confidenza minima | Distanza esclusa | Controlli migliorati / valutabili | Coefficienti positivi |
| --- | ---: | ---: | ---: |
| 1 | 0 pixel | 8/9 | 9 |
| 1 | 3 pixel | 5/6 | 5 |
| 90 | 0 pixel | 5/6 | 6 |
| 90 | 1 pixel | 6/6 | 6 |
| 90 | 2 pixel | 6/6 | 6 |
| 90 | 3 pixel | 5/5 | 5 |
| 100 | tutte | 0/0 | 0 |

A soglia 90 e con l'esclusione fino a tre pixel, la riduzione mediana dell'RMSE nei cinque controlli che conservano supporto è del 31,1%. Il quadrante 0 del CCD 82, che peggiorava senza fascia, migliora nel controllo con fascia. Un diverso quadrante del CCD 83 perde abbastanza celle da risultare non valutabile alla fascia massima. Questo confronto misura la sensibilità alla separazione spaziale fissando la verifica. Non dimostra assenza di correlazione, equivalenza di PSF o calibrazione assoluta. Le due repliche del rapporto sono identiche. Zero avvii PixInsight e zero chiusure scientifiche.