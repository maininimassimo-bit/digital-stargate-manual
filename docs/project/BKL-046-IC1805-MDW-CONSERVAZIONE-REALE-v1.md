# BKL-046 — Conservazione della struttura osservata su IC 1805

Il confronto usa segnali reali di tre pose CFHT e del mosaico IGAPS corretto per offset. Il riferimento indipendente è la mappa Hα MDW, campionata e registrata negli ingressi storici. Escludo dal fit il quarto delle aperture con intensità MDW più alta, fissato prima di usare i valori delle pose. Il controllo geometrico esclude lo stesso numero di aperture dalla stima di ogni blocco, distribuite regolarmente nell'ordine delle celle. Ogni piano è stimato fuori dal blocco e dal margine. Tutte le politiche sono valutate sulle stesse aperture.

Delle cinque geometrie precedenti, una copre almeno l'80% delle 82 aperture registrate con la soglia di 20 aperture di addestramento. È la partizione 24/12/4, con sei blocchi e tutte le 82 aperture valutate. Le altre geometrie coprono 62, 56, 35 e 30 aperture e restano nel rapporto.

| Osservazione | Proiezione conservata dal piano senza maschera | Esclusione geometrica | Maschera MDW | Intervallo MDW togliendo un blocco alla volta |
| --- | ---: | ---: | ---: | ---: |
| CFHT 2215252 | 60,7% | 62,1% | 76,4% | 64,0–79,4% |
| CFHT 2235320 | 63,2% | 64,5% | 76,1% | 72,3–78,0% |
| CFHT 2235540 | 62,7% | 64,0% | 75,4% | 71,5–77,3% |
| IGAPS con offset | 69,4% | 72,3% | 84,1% | 75,9–86,2% |

Il rapporto misura la proiezione della struttura residua sul tracciante MDW rispetto alla proiezione osservata prima della sottrazione. Entrambe sono centrate per blocco. Un offset costante per blocco conserva per costruzione questo indicatore, che quindi è informativo sul piano e non sugli zeri assoluti. L'intervallo esclude un blocco dal punteggio a fit invariati e descrive la sensibilità geometrica. Le pose riusano regioni dello stesso cielo. Il risultato non converte il segnale tra le bande e le PSF, non misura il flusso assoluto e non qualifica la prova nativa.

Due ricalcoli con cache vuota hanno prodotto lo stesso rapporto. Verificati interprete, DLL Python e 921 file NumPy. Il riproduttore riceve la directory di output con il protocollo, la radice degli archivi su H e la directory delle librerie. DIFFUSE_BACKGROUND/1 e /3 restano aperti, con zero chiusure scientifiche e zero avvii di PixInsight. [Controllo precedente con iniezioni e maschera SHASSA](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/187133740385bcef0a41d251edb504d1fa96999c)

Rapporto SHA-256 `7979b533c30c4f0a5c8fddcf657fb316449e3a0e3fe1cd51cb213f73e064b913`. Fascicolo `BKL046-MARS-IC1805-MDW-conservazione-reale-v1.zip` verificato su H fisico. SHA-256 `2ad4e5e68fc6b7343f7a7c327dd8d9ef05f24a74d56a75baa55ae3eaa1d4320a`.
