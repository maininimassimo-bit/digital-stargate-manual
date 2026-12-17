# M8 · Sfocatura controllata sulle fasce interamente osservate

Il banco precedente su riquadri di 4″ non ha prodotto divisioni valutabili. Questa estensione esplorativa usa riquadri di 2″. Ogni riquadro ha tutti i quattro centri osservati, ciascuno con impronta 5×5 completa in entrambi i cubi. Si escludono dai dati di addestramento i riquadri distanti al massimo due indici dai riquadri di verifica. Il codice controlla che nessun campione del reticolo comune usato dalle impronte di addestramento ricada nelle impronte di verifica. Restano sei divisioni valutabili su 24.

| Coppia | Guadagno | Sfocatura del primo | Sfocatura del secondo | Sfocatura e guadagno |
| --- | ---: | ---: | ---: | ---: |
| 1 settembre / 30 agosto | 2,262 · 0/2 | 0,988 · 1/2 | 0,915 · 2/2 | 2,229 · 0/2 |
| 1 settembre / 31 agosto | 0,760 · 3/3 | 1,004 · 2/4 | 0,929 · 4/4 | 0,701 · 3/3 |

I valori riportano la mediana dell'RMS delle righe NB659 rispetto all'identità, poi il numero di miglioramenti sui casi con modello valutabile. Nella seconda coppia una divisione è respinta dal modello a guadagno e dal modello combinato. La terza coppia rimane senza riquadri completi. La sfocatura di prova del secondo cubo riduce l'errore nel 6/6 delle divisioni disponibili. In tutti quei casi viene scelto sigma 1″, il limite superiore della griglia. Nessun valore è qualificato come stima della PSF.

Le fasi riusano lo stesso cielo e le date in tabella identificano i prodotti. Il risultato dimostra sensibilità a questo filtro sintetico, con supporto limitato. Resta da confrontare una PSF misurata e verificare riduzione e risposta effettiva. Nessuna prova PixInsight.

Riproduzione con Python 3.12 e il runtime NumPy/Astropy fissato. Passare a misura.py runtime, directory dei tre FITS, directory baseline, split spaziali, codice del controllo angolare, directory della prova precedente e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Le esecuzioni dai FITS su H: e dal pacchetto K: hanno prodotto SHA-256 5757328BB94433BDEDCB5D1CF00BD4A5554DEE44C3229370ECA3B21544FFF980. [Limite del protocollo precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/9d2af7eb55818d51952c9c2af5023c2f279c79da)