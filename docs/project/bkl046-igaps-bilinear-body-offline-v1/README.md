# BKL-046 · Corpo PJSR bilineare e comparatore IGAPS

Il corpo richiama la primitiva bilineare già fissata per ogni posa e fase dei 266 riquadri. L'adattatore chiamante possiede le immagini, le operazioni su disco, la directory per singola richiesta e la verifica degli ingressi. Il corpo consuma il contesto una sola volta, conserva gli errori di rilascio e richiede la sigillatura dell'inventario privato dopo aver verificato tutte le uscite e completato i rilasci delle immagini. L'inventario numerico è un ingresso del comparatore.

Il collaudo Node usa un adattatore simulato che verifica i byte degli ingressi, emula le chiamate Image, serializza le regioni interne e produce l'inventario effettivamente letto dal comparatore Python. Chiude 3.192 risorse su 3.192. Il comparatore verifica 2.660 immagini e 3.990 varianze senza errori. Il rapporto coincide byte per byte con il collaudo aritmetico di riferimento.

Il collaudo negativo verifica riuso, manifesto errato, inizializzazione parziale della directory, conteggio campioni, esportazione e fallimento del rilascio di un'immagine. Conserva la risorsa e l'errore nel caso di rilascio fallito. Nessun caso negativo sigilla l'inventario.

Il pacchetto collega il corpo e il comparatore attraverso un adattatore di prova. L'adattatore PixInsight, la custodia e il legame delle ricevute al processo originale devono essere implementati e revisionati per la prova nativa. Zero ammissioni richieste e zero esecuzioni native. Il criterio NOISE_FLUX/3 resta aperto.
