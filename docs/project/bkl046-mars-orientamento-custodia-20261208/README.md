# BKL-046 · Custodia dei file del launcher MARS/ZTF

Il modulo verifica l'impronta del manifest revisionato, controlla il suo inventario e mantiene aperti handle NTFS di sola lettura con condivisione limitata alla lettura. Il chiamante può riconfermare le identità prima del passaggio al padre R4 mantenendo il contesto aperto. Il collaudo ha trattenuto i 164 membri del bridge di orientamento. In una replica, un processo distinto ha tentato scrittura e rinomina dei file, e la rinomina delle directory, durante la custodia. I tentativi sono stati respinti e i file sono tornati disponibili dopo la chiusura degli handle.

Sono stati respinti un membro alterato, un manifest difforme, un ingresso obbligatorio mancante, due nomi equivalenti per Windows e un percorso con risalita al padre. Due esecuzioni hanno prodotto lo stesso riscontro. Questa misura prepara il passaggio al launcher integrato. Nessuna modifica all'installazione, nessuna ammissione R4 e nessun avvio PixInsight.
