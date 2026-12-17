# BKL-046 · verifica degli ingressi IGAPS per la candidata v5

Ho verificato i 532 piani Float32 su K e i byte dell'archivio su H. Ho ricalcolato 3.990 varianze su 266 coppie di riquadri e cinque fasi. Il calcolo indipendente sottrae le pose prima di applicare il kernel bilineare separabile. La differenza relativa massima rispetto al manifesto congelato e 6,66 × 10⁻¹⁶. Due calcoli hanno prodotto lo stesso rapporto.

Il rapporto conferma gli ingressi e il riferimento numerico. Il riferimento usa aritmetica offline e nessuna uscita PixInsight. Il pacchetto da revisionare e IGAPS v5. Nei commenti e nelle revisioni delle PR 586, 627 e 648 consultati non risultano verbali con l'impronta esatta. Il rilascio in produzione richiede i verbali autenticati ARB e RQ, l'autorizzazione alla distribuzione e l'ammissione R4.

A fine controllo il registro canonico era libero e PixInsight chiuso.
