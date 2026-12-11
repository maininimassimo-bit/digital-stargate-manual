# BKL-046 · Ingresso PJSR per il confronto fotometrico

L'ingresso per visita acquisisce in custodia immagine e maschera, le apre con il lettore FITS senza normalizzazione, verifica il legame con la finestra, legge i timbri attraverso il decoder e ne controlla l'impronta prima del fit. La ricevuta del calcolo è restituita al chiamante dopo la chiusura delle finestre e il rilascio degli handle, con ultima verifica di validità della richiesta.

Il collaudo esegue in Node l'ingresso, il calcolo e il codice che chiama le API PJSR, con testimoni per ImageWindow, CryptographicHash e il broker. Riproduce 1.232 magnitudini su 616 campioni e 14 visite. Verifica che i risultati vengano scartati in caso di apertura fallita, più finestre, finestra senza identità, raster normalizzato, perdita della validità o chiusura fallita. Due esecuzioni hanno prodotto rapporti byte per byte identici.

Eseguire node verifica.cjs <geometria> <timbri-originali> <intestazioni> <impronte> <magnitudini-di-riferimento> <nuovo-rapporto>. I file provengono rispettivamente dagli archivi Lettura-Raster, Kernel, Codifica-FITS, Custodia-Timbri e Kernel. Il collaudo usa gli archivi già verificati.

Restano da collegare e qualificare il broker delle immagini e la pubblicazione sotto il launcher R4, poi verificare le convenzioni di lettura nel runtime PixInsight dopo l'ammissione. Il rapporto attesta il collaudo in Node con testimoni.