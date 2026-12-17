# BKL-046 | Maschera di fondo fissata dalle notti donatrici di M20

Per ogni notte ZTF valutata, la maschera usa esclusivamente le altre tre immagini originali. Si sottrae un piano a ciascuna notte donatrice e si cercano residui positivi sopra due scale robuste. Si richiede l'accordo di almeno due notti o di tutte e tre, quindi si estende l'esclusione alle quattro celle adiacenti. La maschera viene calcolata prima delle iniezioni e rimane fissa. Una perturbazione artificiale della notte riservata lascia invariata la sua maschera.

Il programma riproduce il controllo archiviato con sagoma nota. Usa le sue iniezioni effettuate prima della mediana di cella e il supporto comune ad almeno metà del profilo per tutte le forme. Si valuta il recupero del flusso e del profilo L2 entro il 5%, oltre allo spostamento del fondo. La maschera operativa non riceve la sagoma iniettata.

| Celle | Forma | Recuperi senza maschera | Recuperi con 2 o 3 notti concordi | Recuperi con sagoma nota |
| --- | --- | ---: | ---: | ---: |
| 16 pixel | Circolare | 8/24 | 8/24 | 24/24 |
| 16 pixel | Ellissi a 30° e 120°, ciascuna | 0/24 | 0/24 | 24/24 |
| 32 pixel | Circolare | 8/16 | 8/16 | 16/16 |
| 32 pixel | Ellissi a 30° e 120°, ciascuna | 0/16 | 0/16 | 16/16 |

Nessuna iniezione cambia esito con le maschere osservate. Sul profilo circolare a 16 pixel, imponendo anche la stabilità del fondo originale, i successi scendono da 8 a 4 con il consenso di due notti e da 8 a 6 con l'unanimità. Passando al fondo differenziale rispetto alla mediana delle tre notti, entrambi tornano a 8. La forma nota costituisce un controllo superiore e nel campione la regola ricavata dalle sole notti donatrici non ne riproduce il recupero.

I 120 casi riusano quattro notti e le stesse geometrie. Il risultato lascia aperta una selezione operativa del segnale diffuso e la prova nativa con PixInsight.

Riproduzione con `OPENBLAS_NUM_THREADS=1` e `python -I -S -B misura.py RADICE_ARCHIVIO OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.