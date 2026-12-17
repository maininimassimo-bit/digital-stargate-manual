# BKL-046 | Verifica dei picchi di ricomposizione su NGC104

Lo stesso rilevatore congelato su NGC288 è stato applicato alle pose ACS F606W di NGC104, con identiche soglie di tre e cinque scale, distanza dalla scia e raggio di abbinamento. Il programma riproduce il rapporto originale di NGC104 prima di analizzare i picchi. Il confronto comune include la somma diretta e il raccordo coseno da 3 pixel con allineamento sulle ali. In NGC104 anche la posa di riferimento è allineata sulle ali. In NGC288 il riferimento è allineato con la soluzione Gaia.

| Campo | Confronti riutilizzati | Picchi senza riscontro con somma diretta | Picchi senza riscontro con raccordo sulle ali |
| --- | ---: | ---: | ---: |
| NGC104 | 4 | 0 | 2 |
| NGC288 | 40 | 0 | 14 |

Entrambe le soglie danno gli stessi conteggi in ciascun campo. I due conteggi di NGC104 vengono dallo stesso abbinamento guida–riferimento, con un picco per ciascuno dei due anelli di fondo. NGC104 contribuisce con una sorgente e una sola posa lunga misurabile. Nello stesso abbinamento il raccordo migliora sia l'errore di flusso sia il residuo RMS di gradiente rispetto alla somma diretta. Il controllo dei picchi aggiunge quindi informazione anche quando entrambi questi indicatori migliorano.

I risultati misurano il disaccordo con la posa di riferimento e condividono guide e anelli. Resta aperta la stima di un tasso di falsi rilevamenti, la generalizzazione a casi indipendenti più numerosi e la conferma nativa in PixInsight. Due esecuzioni hanno prodotto lo stesso JSON.

Riprodurre con Python `-I -S -B misura.py` e `OPENBLAS_NUM_THREADS=1`, passando le cartelle della ricomposizione NGC104, del rilevatore NGC288, del runtime NumPy/Astropy e di SciPy 1.16.3, quindi un percorso di uscita assente. [Ricomposizione originale NGC104](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/dcf4d32e4ade5282305401707539ab9408404b2d/docs/project/bkl046-acs-ngc104-real-saturation-recomposition-20261207) · [Rilevatore congelato NGC288](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/88a2b4534e1a1f316fbe84919ffcfd5cea2a7dd3)
