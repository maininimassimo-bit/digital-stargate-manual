# BKL-046 · Sequenza verificata di riduzione A826

Il log ESO conserva undici comandi. Il primo grafo legava 238 voci SOF ai produttori e ai file d'archivio. Il suo lettore riconosceva però soltanto i sei comandi con il prefisso likwid-pin. Il grafo v2 recupera anche muse_create_sky e i quattro muse_scipost, inclusi i rispettivi argomenti. Un secondo lettore confronta in ordine le undici invocazioni e conserva il numero di riga del log per ogni riscontro.

| Ricetta | Invocazioni | Reiezione cosmica osservata | Drizzle osservato |
| --- | ---: | --- | --- |
| muse_scibasic | 5 | — | — |
| muse_create_sky | 1 | mediana, 15 sigma | pixfrac 0,6 e ld 1 |
| muse_scipost | 4 | mediana, 15 sigma | pixfrac 0,8 e ld 1 |
| muse_exp_combine | 1 | mediana, 10 sigma | pixfrac 0,6 e ld 1 |

La somma delle durate registrate è 7.837 s. Il percorso più lungo del grafo vale 3.374 s con quelle stesse durate e risorse illimitate. Il SOF di ognuna delle quattro scibasic scientifiche include le due uscite della ricetta del cielo. Il piano conserva questa dipendenza. Le quattro catene scientifiche possono avanzare separatamente dopo la ricetta del cielo, ciascuna dalla riduzione di base alla post-elaborazione. La ricostruzione finale resta a valle delle quattro tabelle ridotte. Le durate storiche misurano il sistema ESO e il calcolo del percorso non include la contesa per memoria, storage o CPU. Su DSG-Shared il margine osservato di RAM e commit richiede misure per singola ricetta prima di pianificare concorrenza.

Questo incremento recupera comandi e parametri osservati. Rimangono da qualificare la release storica, l'identità della LSF della posa cielo, la ricostruzione delle quattro tabelle e la parità scientifica. Il margine di ritaglio già verificato per pixfrac 0,6 e 10 sigma nella fixture AIP riguarda la configurazione della combinazione finale. La produzione è rimasta separata da queste letture.

Due riletture del log con il verificatore separato hanno restituito il rapporto con SHA-256 f02364c8dbcd3b26d72a8028dcee6ad59f37a4f2a4e6bd408b912a9f0d50720. Il controllo respinge il grafo precedente e si arresta quando manca un comando.
