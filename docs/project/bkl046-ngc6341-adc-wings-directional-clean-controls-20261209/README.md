# BKL-046 | Controllo direzionale delle ali nelle pose brevi di NGC 6341

La prova riproduce il campione precedente delle pose ACS F606W da 5 s e 0,5079 s. Entrambe hanno nucleo valido per tutte le stelle considerate. Il gruppo di controllo ha nucleo integro anche nella posa da 90 s. Le altre stelle hanno il bit A/D 2048 nella posa lunga e sono divise per presenza del bit 4096. Il fit misura solo le due pose brevi, con lo stesso centro fisso e lo stesso ePSF. L'esclusione delle colonne e quella delle righe usano lo stesso numero di pixel per ciascuna stella, in un supporto DQ zero simmetrico.

| Nucleo nella posa lunga | Misurabili da tutti i metodi | P90 assoluto, supporto simmetrico | Esclusione colonne | Esclusione righe |
| --- | ---: | ---: | ---: | ---: |
| Integro | 545/844 | 184,62% | 258,62% | 225,54% |
| 2048 senza 4096 | 117/123 | 37,58% | 65,83% | 54,30% |
| 2048 con 4096 | 182/184 | 31,80% | 38,77% | 31,18% |

Il P90 riguarda il rapporto tra il flusso per secondo della posa da 0,5079 s e quello della posa da 5 s, meno uno. L'esclusione delle colonne peggiora la coda in tutti i gruppi, anche se entrambi i nuclei sono integri nelle due pose confrontate. Questo controllo dimostra che la scelta direzionale può modificare anche la ripetibilità dei riferimenti brevi. [Confronto con la posa lunga](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/117b84d24d536b201845cde4fe6fc106bb3473d2)

La sovrapposizione per ampiezza e posizione resta scarsa. Dei 21 abbinamenti storici, soltanto 13 sono misurabili con tutte le maschere, con sette controlli distinti per gli 11 abbinamenti senza 4096 e due controlli per quelli con 4096. I tre gruppi non rappresentano la stessa distribuzione di luminosità. Il controllo lascia aperti l'origine fisica degli scarti, il flusso assoluto e il confronto con PixInsight.

Riproduzione con `OPENBLAS_NUM_THREADS=1` e `python -I -S -B misura.py RADICE_H RADICE_PACCHETTI OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.