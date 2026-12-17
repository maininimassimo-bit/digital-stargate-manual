# BKL-046 | Ripetibilità dei contrasti osservati di M20 con maschere VPHAS+

Il controllo riproduce byte per byte il rapporto dei contrasti osservati. Mantiene le 27 coppie selezionate con il residuo NB659 dopo la stima del continuo e le 22 selezionate con la banda r. Le graduatorie usano solo VPHAS+. In ogni coppia entrambe le regioni appartengono al settore escluso dal fit. Il confronto con Huber senza maschera usa le quattro esclusioni già fissate nel test delle iniezioni. La maschera agisce soltanto sulle celle di stima. [Origine delle quattro maschere](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/0e6ce4586d578367d0c1ba09fc75f4e053230b1e)

| Celle escluse | Coppie NB659 con MAD temporale diminuita / aumentata | Coppie r con MAD diminuita / aumentata |
| --- | ---: | ---: |
| NB659 alte | 19 / 8 | 11 / 11 |
| NB659 basse | 8 / 19 | 11 / 11 |
| Residuo di continuo alto | 16 / 11 | 7 / 15 |
| Residuo di continuo basso | 14 / 13 | 9 / 13 |

Escludere le celle NB659 più alte riduce la MAD in 19 delle 27 coppie selezionate con il residuo Hα. La mediana delle MAD passa però da 0,1269 a 0,1281 DN. Escludere le celle col residuo di continuo più alto la riduce a 0,1253 DN, ma in banda r peggiora 15 coppie su 22. In tutte le varianti resta invariato, per ogni coppia, il conteggio delle visite con contrasto positivo. La media del contrasto è conservata dal vincolo del modello.

Il confronto usa quattro visite già analizzate e campioni che possono condividere celle. Le differenze di ripetibilità non qualificano il flusso assoluto o una regola operativa per il fondo diffuso. Resta aperto il confronto nativo con PixInsight.

Riproduzione con `OPENBLAS_NUM_THREADS=1` e `python -I -S -B misura.py RADICE_H RADICE_PACCHETTI PACCHETTO_MASCHERE RUNTIME_ASTROPY OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.