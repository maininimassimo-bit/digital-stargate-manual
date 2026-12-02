# BKL-046 · Matrice delle evidenze v582

La matrice collega 79 file di 16 dossier, da v566 a v581, agli oggetti Git del commit `a41d872bb31e8457a48cc955e4993200d0ce3df9` della PR #659. Per ogni file sono verificati dimensione, SHA-256 locale e identificativo Git. Il verificatore rilegge la matrice v565 e il registro v514 prima di attribuire le nuove evidenze. Due esecuzioni hanno prodotto lo stesso SHA-256 `f86e48aaa5b1a92b5b4ca44694efcf99111c2028281dfdb058c9c3b6b634b670`.

- **FILTER_COLOR/1 e /4.** Sono documentati nove abbinamenti Gaia–HST e 54 misure di banda, con uno scarto assoluto massimo del 16,97%. Rimangono da verificare la provenienza delle scale di calibrazione, gli effetti delle epoche osservate e la riproduzione nativa nel protocollo scientifico.
- **SATURATION_BLEND/3.** I dati STIS localizzano la saturazione sul rivelatore. Il confronto con CaT misura la forma relativa di BY Boötis e il test di risoluzione ne fissa i limiti. Restano da validare il flusso assoluto ricostruito e il recupero su casi indipendenti nel dominio previsto.
- **Consegna della conoscenza.** Il trasferimento dei rapporti storici 673 e 682 è verificato. Altri 706 rapporti sono fuori da questo trasferimento verificato. Restano aperte la ricostruzione remota del file integrale e la verifica completa su GitHub.

La matrice conserva il perimetro di 4.920 requisiti e 14.521 criteri di tracciamento. Restano aperti 25 assi scientifici in sette famiglie e 19 criteri finali dell'Owner. Nessun criterio viene promosso.

Il verificatore usa l'indice pubblicato, le copie archiviate su H: e la risposta degli oggetti Git all'albero `6227e0f94e28ec236dc4045dbec42853d82986f3`. La risposta originale dell'API è conservata con il dossier locale. Il ramo di lavoro ha ricevuto questa matrice dopo il commit fotografato.
