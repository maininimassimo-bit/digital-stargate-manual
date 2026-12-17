# BKL-046 — Rendiconto del fondo diffuso e dei riferimenti ottici

Il rendiconto collega cinque riscontri riletti per impronta allo studio e al file di conoscenza. Quattro riguardano il fondo diffuso. Il quinto documenta il collaudo con dati di prova del verificatore Gaia DR3/SP e resta preliminare alla qualificazione dei materiali MARS. La riconciliazione aggiunge riferimenti parziali a due assi e sette criteri Owner. Le altre voci sono state conservate.

| Evidenza | Risultato che entra nel rendiconto |
| --- | --- |
| [Riproduzione IC 1805](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/1d0b2434829a1c865a4fb88a758c502a0d138a2b) | 3.528 misure digitali rigenerate dagli ingressi originali. |
| [Trasferimento a M8–M20](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/0f45c848402e88ef26b3cdb2248548ee5d574bc0) | 1.323 prove su 27 coppie. Il profilo largo centrale resta interamente fuori dalle esclusioni a 128 ADU nei due campi. |
| [Maschera ottica SHASSA](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/187133740385bcef0a41d251edb504d1fa96999c) | Le due varianti lasciano 9 e 10 celle al bordo sinistro. Entrambe richiedono astensione con il minimo fissato a 12. |
| [Struttura osservata su IC 1805](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/8ac36537fd5c2b2da19e16fdd6daa3e733891def) | Nell'unica geometria con copertura sufficiente, il piano con maschera MDW conserva il 75,4–84,1% della proiezione osservata. Restano da qualificare la fotometria assoluta e il confronto tra bande e PSF. |

Per DIFFUSE_BACKGROUND/1 occorrono un riferimento diffuso indipendente in banda larga, incertezza fotometrica misurata e il controllo congiunto di flusso e forma su campi fissati prima dell'esecuzione. Per DIFFUSE_BACKGROUND/3 occorre verificare la copertura di ogni bordo e mantenere nel protocollo nativo i casi a supporto insufficiente e quelli in cui la struttura larga sfugge alla maschera. Entrambi gli assi restano aperti.

Due esecuzioni del generatore hanno dato gli stessi byte. Il rendiconto conserva 4.920 requisiti e 14.521 criteri di tracciamento. Restano aperti sette famiglie, 25 assi scientifici e 19 criteri Owner. Nessuna chiusura scientifica, nessuna ammissione richiesta e nessun avvio di PixInsight. Il documento accompagna il fascicolo archiviato. La consegna integrale su GitHub e la baseline finale di conoscenza restano aperte.

SHA-256 del rendiconto `a78b8c611da07a41c0bdb9f5ca2883a3287548aeacf089bc49cba377effea1fd`. SHA-256 dell'addendum di conoscenza `41509ee15b6a583140b48da23c29435df35dfea1399b2a1a1fb8508986f74775`. Il fascicolo `BKL046-fondo-diffuso-riconciliazione-v2.zip` è stato verificato su H fisico. SHA-256 `74b5af9708fa01a474897171c6eaee326d37872f209d10dfaba734d5d08c0ad6`.
