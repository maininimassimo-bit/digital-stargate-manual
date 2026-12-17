# BKL-046 — Misura congiunta F300X delle stelle di riferimento Gaia

Il test usa le cinque pose del programma 15988-54. Tre pose stimano la posizione e due verificano il segnale alla posizione fissata. Il modello usa i pixel originali di UVIS2, scarta DQ diverso da zero e pesa i contributi con ERR. Gli offset sono riferiti alla previsione Gaia nel WCS di ciascuna posa. Il modello gaussiano è uno strumento di rilevazione. Le incertezze formali dipendono da ERR e non includono una covarianza calibrata.

Con la griglia congelata a ±4 pixel, nessuna delle sette sorgenti soddisfa tutti i criteri. Tre superano i criteri di segnale e accordo fra gruppi ma raggiungono il bordo inferiore. La variante esplorativa a ±8 pixel conserva le stesse pose trattenute e colloca all'interno della griglia i massimi di queste tre sorgenti. I rapporti segnale-rumore nelle pose trattenute, valutati alle posizioni stimate dalle altre tre, sono 20,87, 16,83 e 7,67. Nessuno dei 28 controlli spostati supera i criteri in entrambe le analisi.

Le tre sorgenti esplorative sono insufficienti per una trasformazione affine verificata togliendo una stella per volta. Il test riguarda una singola visita F300X. Rimane da validare il trasferimento alle visite e ai filtri dei subarray P330E. Zero chiusure scientifiche.
