# NGC288 · Verifica del calcolo fotometrico JavaScript

Il calcolo lavora su matrici orientate come il rivelatore, con segnale, correzione di area e DQ intero. Ricostruisce la componente satura attorno al nucleo, i vincoli di supporto, la mediana dei due anelli e i confronti con le due pose brevi. L'adattatore del banco legge i FITS e consegna al calcolo solo gli ingressi. Il confronto con l'esito Python avviene separatamente.

In Node v24.22.3 coincidono gli esiti discreti e i conteggi di tutte le 192 combinazioni. Lo scarto massimo è 2,01 × 10⁻¹¹ e⁻/s sui flussi e 1,76 × 10⁻¹³ punti percentuali sui confronti. Dimensione errata, DQ frazionario e PAM non positivo vengono respinti. Due esecuzioni producono rapporti identici.

Il calcolo non dipende dal lettore FITS nativo. Il testimone PixInsight dovrà verificare orientamento, scala dei campioni e decodifica dei DQ prima della misura. L'esecuzione di PixInsight resta soggetta ad ammissione R4.
