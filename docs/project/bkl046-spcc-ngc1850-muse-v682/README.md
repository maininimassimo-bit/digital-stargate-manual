# BKL-046 · NGC 1850 · controllo astrometrico dei ritagli MUSE v682

Prova offline distinta dal collaudo PixInsight. Si è verificato se i ritagli del cubo ESO MUSE ADP.2021-03-22T08:24:27.277 consentissero di estrarre spettri indipendenti per le tre sorgenti Gaia già misurate nelle immagini HST/WFC3.

Il continuo mediano fra 5100 e 5300 Å in aria è stato fittato con una gaussiana circolare e fondo costante entro 5 spaxel dalla coordinata Gaia proiettata con il WCS del cubo. Le coordinate Gaia sono state propagate con i moti propri all'epoca media approssimata del cubo. Il diagnostico misura la distanza dal centroide fittato, con soglia di accettazione di 0,35 secondi d'arco e ricerca limitata a ±2 spaxel per asse.

| Sorgente Gaia DR3 | Distanza del fit (arcsec) | Fit al limite |
| --- | ---: | --- |
| 4661271072268077952 | 0,566 | sì |
| 4661271076597871488 | 0,566 | sì |
| 4661271076629345152 | 0,539 | sì |

Due esecuzioni hanno prodotto JSON identico. Le distanze descrivono il risultato di fit vincolati e non forniscono una misura affidabile dell'errore assoluto del WCS. Il fondo affollato può trascinare il fit verso altre sorgenti. Nessuna identificazione supera il controllo e nessun rapporto di flusso è stato ricavato. L'origine degli scarti HST residui resta aperta, come le sette famiglie scientifiche di BKL-046.

Per riprendere il confronto occorre registrare il cubo su un insieme di sorgenti di riferimento indipendenti e verificare astrometria e contaminazione sulle tre sorgenti bersaglio, oppure identificare spettri pubblicati con una corrispondenza astrometrica verificabile.

## Riproduzione

Eseguire verifica.py con tre argomenti, la radice dell'archivio BKL-046, la directory di lavoro v682 e il percorso dei pacchetti Python (NumPy, Astropy, SciPy). Gli ingressi e le impronte sono in ingressi.json e nello script. I ritagli FITS e i metadati ESO originali sono conservati nell'archivio su H:.

[Archivio ESO e accesso SODA](https://www.eso.org/cms/eso-data/programmatic-access.html)
