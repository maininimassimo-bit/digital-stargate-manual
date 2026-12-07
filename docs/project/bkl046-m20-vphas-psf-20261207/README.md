# BKL-046 · Trasferimento PSF tra le bande VPHAS+ Hα/r/i

La prova rilegge le tre immagini OmegaCAM e le mappe di confidenza. Per ogni CCD seleziona fino a 48 stelle del catalogo già abbinato, distribuite in declinazione e con r ≤17,6. I timbri con confidenza insufficiente, bordo, saturazione, segnale basso, centratura o momenti anomali restano nel conteggio delle esclusioni. Si sottrae il fondo mediano di corona e si ricentra ciascun timbro con interpolazione bilineare. La crescita di flusso è normalizzata all'apertura di raggio 12 pixel.

In ogni CCD misurabile, la metà nord addestra il kernel valutato a sud e viceversa. Il modello convolge ciascuna banda con una gaussiana per portare il suo momento radiale verso quello della banda più larga nel gruppo di addestramento. Sono valutate 303 stelle su sette CCD, per 14 confronti. Sul CCD 85 solo sei stelle superano i controlli, una numerosità insufficiente per due metà indipendenti.

| Raggio dell'apertura nativa | Differenza mediana di energia fra bande, prima | Dopo |
| --- | ---: | ---: |
| 3 pixel | 4,19 punti percentuali | 1,76 punti percentuali |
| 5 pixel | 2,82 punti percentuali | 1,52 punti percentuali |
| 8 pixel | 1,56 punti percentuali | 1,22 punti percentuali |

Le differenze sono mediane tra i gruppi di verifica. Tutti i 14 confronti migliorano ai tre raggi con il kernel stimato sulle altre stelle. Restano le differenze di forma, le ali oltre l'apertura di normalizzazione e il trasferimento della PSF al fondo diffuso. L'esito riguarda le sorgenti stellari selezionate e l'asse FILTER_COLOR/3 resta aperto. Due esecuzioni hanno prodotto byte identici.

- [Cataloghi stellari VPHAS+ già abbinati](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/53ecd3a39411c04bcd36258d63b98df4588ec3eb)
- [Qualifica scientifica delle tre immagini e dei pesi](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/3337a6005850d4436f0aac14e6d0865c57650b7b)
