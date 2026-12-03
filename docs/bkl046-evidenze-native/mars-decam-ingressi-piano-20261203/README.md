# BKL-046 · Ingressi effettivi del piano DECam

Il piano candidato fissa i due FITS pilota alloggiati su H fisico. Entrambi sono stati verificati con SHA-256, CHECKSUM e DATASUM FITS. La rilettura ha confermato 2.046 × 4.094 campioni Float32 e dieci valori sentinella complessivi. Restano da qualificare orientamento e rilettura PJSR sulla build installata.

La SHA-256 del catalogo MARS DR2 locale coincide con il descrittore. La candidata usa una riga abilitata con il percorso del file. La stessa forma è usata dal codice pubblico del connettore PixInsight, ma resta da confermare sulla build della VM. [Codice del connettore al commit d0490ca](https://github.com/mxcoppell/pixinsight-connector/blob/d0490ca11e3313291adcdc7d16090d50e18a02ec/src/tools/processes.mjs#L619-L620)

Sono fissate le impostazioni del profilo isolato 221, della libreria v8 e del modello MGC. Nessuna approvazione, ammissione canonica o esecuzione PixInsight. Il piano non autorizza un avvio.
