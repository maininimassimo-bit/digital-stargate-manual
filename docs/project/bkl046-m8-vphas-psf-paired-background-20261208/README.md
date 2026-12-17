# M8 · Effetto del fondo locale sulla verifica PSF a 4″

Il confronto ricalcola il risultato a fondo costante del rapporto precedente e verifica che coincida partizione per partizione. Mantenendo i kernel stellari e le soglie, confronta fondo costante, piano robusto e superficie quadratica robusta stimati fra 5,5″ e 7,5″. Per ogni partizione usa soltanto le stelle accettate da tutti e tre gli stimatori e richiede almeno otto misure appaiate. Le tolleranze restano 3 punti percentuali sul valore assoluto dell'errore mediano con segno e 8 punti sul 90° percentile dell'errore assoluto.

| Banda | Partizioni appaiate | Fondo costante entro soglia | Piano entro soglia | Quadratico entro soglia | Peggior P90 costante → piano → quadratico |
| --- | ---: | ---: | ---: | ---: | ---: |
| NB659 | 9 | 2 | 3 | 4 | 27,31 → 42,00 → 19,85 punti percentuali |
| r | 12 | 8 | 8 | 10 | 25,31 → 26,49 → 7,35 punti percentuali |
| i | 12 | 6 | 6 | 6 | 9,26 → 9,32 → 8,51 punti percentuali |

Nel controllo sintetico con fondo curvo noto, il fondo costante lascia 12,50 punti percentuali di errore massimo e il piano 13,79. La forma quadratica recupera la risposta attesa entro 0,001 punti. Nel cielo reale la stima quadratica riduce gli scarti peggiori rispetto al fondo costante, con miglioramento parziale per NB659. Tre partizioni NB659 hanno ancora meno di otto stelle in comune. Il test non dimostra che la curvatura spieghi tutti gli scarti o che il segnale diffuso sia preservato da questo modello.

La PSF comune VPHAS+–ZTF a 4″ e la calibrazione del diffuso restano aperte. Nessuna prova PixInsight. Riproduzione con `confronta.py <FITS-VPHAS> <rapporto>`. Le due esecuzioni producono SHA-256 6c31bfb722d6d618c54e0edf0c1bdcbed1ea35af3e7af64bb0a8fcc791f2b9ae.
