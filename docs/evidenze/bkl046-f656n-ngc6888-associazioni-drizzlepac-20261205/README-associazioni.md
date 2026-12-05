# BKL-046 · NGC 6888 F656N · associazioni AstroDrizzle

I prodotti ASN confermano tre pose nella visita IFIV01040 e due nella
visita IFIV02020. I trailer di visita riportano rispettivamente otto
e dieci chiamate AstroDrizzle 3.11.0 con associazioni distinte per FLT e
FLC. Le ultime due chiamate per ciascuna visita riportano il completamento
di Final Drizzle e la scrittura dei rispettivi prodotti DRZ e DRC.

Tutti e quattro i passaggi finali leggono la riga 42 di MDRIZTAB e
riportano resetbits 4096, driz_cr True, driz_cr_snr 3.5 3.0,
driz_cr_scale 1.5 1.2, combine_type minmed e updatewcs False.
Il tracciato registra crbit 4096 all'inizio e None in una fase
successiva della stessa chiamata. Il rapporto conserva entrambe le
occorrenze. I log per esposizione esaminati in precedenza si fermavano
alla calibrazione WF32D e non coprivano questi passaggi di associazione.

Il rapporto è stato generato due volte con SHA-256 identico,
b2b913df6762ed22f8c1c93cb8c2bd14b587ac56c48f998532274aa89c21cef4.
Queste evidenze fissano il riferimento da riprodurre. L'esattezza della
maschera pixel per pixel e l'origine delle differenze FLT/FLC richiedono
ancora una riesecuzione con gli ingressi e le WCS effettive.
