# BKL-046 — Sensibilità del residuo di Orione a bias e flat ZTF

Il test riproduce esattamente il risultato primario di Orione e applica 16 combinazioni controfattuali di bias e flat ad alta frequenza. Le otto mappe sono collegate alle quattro visite mediante manifest e impronte del FITS scientifico. Si conservano le 999 celle in coordinate del rivelatore, i pixel DQ ammessi all’80%, la scala di illuminazione del modello e i quattro settori esclusi a turno. Ogni combinazione applica la stessa coppia alternativa a tutte le visite.

La sostituzione usa `(S*F_orig + B_orig - B_alt)/F_alt`. L’immagine scientifica processata `S` è un’approssimazione dell’uscita dello stadio ad alta frequenza. Dopo la sostituzione si ricalcolano le mediane delle celle e si sottrae un piano a ciascuna differenza tra visite, con lo stesso metodo del rapporto primario. Il confronto isola la sensibilità a questa sostituzione, senza ricostruire gli altri passaggi di calibrazione.

| Differenza tra visite | P90 assoluto originale, DN | P90 del cambiamento / P90 originale, minimo–massimo | P90 massimo cambiando solo bias, DN | P90 massimo cambiando solo flat, DN |
| --- | ---: | ---: | ---: | ---: |
| 4 settembre – 25 novembre 2018 | 3,288 | 9,71–16,74% | 0,144 | 0,597 |
| 28 dicembre 2018 – 7 gennaio 2019 | 0,924 | 52,61–56,17% | 0,099 | 0,152 |

Il criterio prefissato del 10% fallisce. Il rapporto fra percentili misura la dimensione della perturbazione e non identifica una quota di varianza spiegata. Tra le combinazioni alternative gli errori assoluti dei singoli coefficienti possono cambiare di oltre 6,5 DN. L’errore di previsione del contributo iniettato nel settore escluso cambia di circa 0,03 DN al massimo. Con contrasto di illuminazione, la previsione migliora negli stessi due settori già favorevoli e, in 14 combinazioni su 16, anche in un terzo settore.

Questo confronto documenta una sensibilità a mappe di calibrazione osservate. Restano aperti la verifica su ulteriori campi con supporto sufficiente, il contributo degli altri stadi e la prova nativa con flat e fondo controllati. M20 aveva supporto insufficiente nel protocollo precedente.

Per replicare, eseguire `calibra.py` con il percorso dell’archivio H:, le directory dei trasferimenti Orione/M20 e Cigno, la directory del runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. Le repliche hanno SHA-256 `d7d0b65630bfa4bc7d4560c3151c9f61087bb76bd02b2c54111613c7df965424`. Nessun avvio PixInsight e nessuna chiusura scientifica.
