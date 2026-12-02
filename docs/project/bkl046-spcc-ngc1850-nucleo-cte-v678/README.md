# BKL-046 · Esecuzione del nucleo Y-CTE di calwf3

È stato compilato ed eseguito il nucleo C di STScI per la simulazione e l'inversione del trasferimento di carica parallelo WFC3/UVIS. Il ponte estrae le tre funzioni dal sorgente HSTCAL vincolato e passa esplicitamente il numero di colonne. Mantiene 2070 righe, la risoluzione della tabella e l'aritmetica delle funzioni. I log della pipeline completi e l'I/O FITS non fanno parte del ponte. È stata usata la PCTETAB indicata nel prodotto FLC di controllo del 2015.

## Prove

- Con intensità delle trappole nulla simulazione e inversione riproducono l'ingresso pixel per pixel.
- Sono state eseguite 16 iniezioni gaussiane con due epoche, due livelli di fondo, due flussi e due distanze dal registro. Ogni inversione è stata ripetuta e ha prodotto gli stessi pixel. Due esecuzioni del verificatore hanno restituito il medesimo JSON.
- Nello scenario del 2010 a riga 1419, con sorgente sintetica da 1.250 e⁻, la perdita simulata nel raggio di 3 pixel è **5,45%** a fondo 1 e⁻/pixel e **1,37%** a fondo 12. Dopo inversione rimane rispettivamente **3,78%** e **0,36%**. La correzione dipende dalla scena e da come il modello attenua la ricostruzione ai bassi conteggi.
- Lo stesso caso all'epoca 2015 con fondo 12 produce una perdita del **7,99%** prima e dell'**1,99%** dopo l'inversione. Queste quantità non misurano il flusso delle stelle del 2010. Le scene sono prive di rumore casuale, con fondo uniforme e profilo gaussiano comune.

## Riproduzione

Passare a compila.py il file wf3cte.c originale, GCC WinLibs 15.2.0 e una destinazione locale. SHA-256 del sorgente, del compilatore, del C generato, della DLL e dei FITS sono registrati nel manifest. Il verificatore riceve la cartella della PCTETAB, la cartella della DLL esatta e le dipendenze Python. Sorgente originale, tabella e binario sono conservati su H.

Il RAW completo della posa di controllo ICZA01BBQ è stato acquisito e verificato in preparazione al confronto su dati reali. Per quel confronto serve riprodurre la conversione RAW→RAZ, inclusi bias, overscan e orientamento dell'amplificatore. I test qui esposti non correggono una posa reale e non chiudono criteri scientifici.

[Sorgente HSTCAL verificato](https://github.com/spacetelescope/hstcal/blob/733bd3e2ff44ecab9721f33b52e7157a1f1eeca7/pkg/wfc3/lib/wf3cte/wf3cte.c) · [PCTETAB CRDS](https://hst-crds.stsci.edu/unchecked_get/references/hst/54l1347ei_cte.fits) · [Modello a livello di pixel STScI](https://hst-docs.stsci.edu/wfc3dhb/chapter-6-wfc3-uvis-charge-transfer-efficiency-cte/6-4-the-pixel-based-model)
