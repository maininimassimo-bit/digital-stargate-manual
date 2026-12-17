# BKL-046 · Scelta del raccordo prima della lettura del riferimento fotometrico

Il replay ACS congela fondo, allineamento sulle ali, supporto e scelta del raccordo con posa lunga e guida. Il riferimento breve entra dopo, per verificare il flusso e il bordo. La selezione delle sorgenti e la soglia del 97% restano quelle dei due studi precedenti.

| Campo | Raccordo o somma scelti | Valutabili con il riferimento | Entro 5%, somma diretta / scelta |
| --- | ---: | ---: | ---: |
| NGC104 | 4 | 4 | 4/4 / 4/4 |
| NGC288 | 108 | 52 | 50/52 / 50/52 |

A NGC288, 56 configurazioni non consentono una scelta per supporto insufficiente fra posa lunga e guida. Altre 56 consentono una scelta, ma il riferimento breve non soddisfa il supporto di verifica. Sulle 52 valutabili, le scelte coincidono con quelle del precedente controllo a supporto condiviso. L'errore mediano assoluto e 1,17% per la somma diretta e 1,20% per il risultato scelto. Il residuo al bordo scende da 361,48 a 314,66 e-/s. Il riferimento e indipendente dalla scelta di raccordo in questa ripetizione, mentre il campione eredita i controlli di ammissione che impiegavano entrambe le pose brevi.

Due esecuzioni hanno prodotto gli stessi byte. Per riprodurre, passare a prova.py la radice con i pacchetti ACS originali e il runtime fissato e usare OPENBLAS_NUM_THREADS=1. confronta.py accetta il nuovo riscontro e quello a supporto condiviso, in quest'ordine. Nessuna prova PixInsight.