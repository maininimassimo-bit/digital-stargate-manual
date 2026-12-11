# BKL-046 | Risposta a basso segnale con copertura Orione–M20 appaiata

La procedura recupera la geometria delle 154 celle di M20 dai FITS vincolati e riproduce le 1.185 celle di Orione. Costruisce quattro sottoinsiemi di Orione con 42, 31, 34 e 47 celle nei rispettivi quadranti. In quello appaiato ogni cella è abbinata nello stesso quadrante e con la stessa appartenenza alle aperture, conservando 28 e 15 celle nelle due aperture. Le distanze tra posizioni relative appaiate sono 43,76 px RMS e 263,88 px al massimo. Le tre selezioni disperse usano semi congelati. Nessun criterio di selezione usa le prestazioni del fit.

| Supporto Orione | Minimo trattenuto a 1 DN | Minimo trattenuto a 2 DN | Esiti congiunti |
| --- | ---: | ---: | --- |
| Appaiato a M20, minimo tra i tre modelli | 79,17% | 79,33% | 0/6 combinazioni |
| Appaiato a M20, migliore dei tre modelli | 81,43% | 84,85% | 0/6 combinazioni |
| Disperso, minimo tra semi e modelli | 92,28% | 92,27% | 12/18 combinazioni |

A supporto appaiato la perdita riproduce l'ordine di grandezza di M20. Tutte le varianti mancano la soglia del 90% nella visita originale. I modelli sui sottoinsiemi dispersi conservano il flusso e restano sotto il 5% di trasferimento tra visite in tutti i casi. Sei combinazioni con Huber superano il limite del 10% di aumento del P90 e perciò non superano il criterio congiunto. Il controllo cambia simultaneamente la posizione delle celle, la quota di celle nelle aperture e i pixel del fondo usati dai fit. Dimostra sensibilità alla selezione spaziale a numerosità fissa e lascia aperta l'identificazione della caratteristica geometrica responsabile.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando in ordine la radice della custodia H, le directory Trasferimento, Correlati, M20-1800, M20-DQ-Sky, M20-Previsione-Cielo, Orione-Trasferimento-Differenziale, M20-Modello-Robusto, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. L'adattatore usa dai sorgenti esatti il campionamento WCS e il fit pubblicati. Nessuna esecuzione nativa o chiusura scientifica.
