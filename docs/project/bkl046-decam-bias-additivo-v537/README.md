# Contributo additivo del master bias alla previsione InstCal S12

Su sei pose si confrontano tre modelli sugli stessi campioni con maschera DQ valida. Tutti usano il master flat citato da InstCal e una scala per amplificatore stimata sui blocchi centrali d'addestramento. I modelli variano soltanto la sottrazione del bias, assente, nominale dal master citato o dal medesimo master ruotato entro ogni amplificatore.

| Regione e contrasto grezzo | Fit in cui il bias citato batte entrambi i controlli | Riduzione relativa del P95 rispetto al modello senza bias |
| --- | ---: | ---: |
| 16–64 pixel, 5–50 ADU | 10/12 | da −0,23% a 2,75% |
| 16–64 pixel, almeno 50 ADU | 12/12 | 1,12–4,97% |
| Centro, 5–50 ADU | 12/12 | 0,09–3,36% |
| Centro, almeno 50 ADU | 12/12 | 1,27–6,37% |

Il peso nominale del master è uno e assume che i valori siano nelle unità del segnale grezzo corretto per overscan. Gli esiti quantificano un vantaggio predittivo condizionato allo stimatore e alla maschera. Le due metà di fit riusano le stesse sei pose. Restano aperti la verifica radiometrica indipendente, il bordo più esterno e la prova nativa con PixInsight.

Il calcolo è avvenuto in memoria e le due repliche coincidono byte per byte.
