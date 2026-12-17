# BKL-046 · Ricomposizione NGC 288 con residui Gaia misurati

Le perturbazioni agiscono solo sulla guida e provengono dal chip e dalla posa già qualificati. Il riferimento breve resta fisso. Per ciascuna famiglia di spostamenti, il confronto usa la stessa intersezione di pixel e conserva la soglia del 97%. Il raccordo scelto senza il riferimento viene fissato al valore nominale.

| Vettori indotti | Casi con supporto su 44 | Somma diretta entro 5% per tutti i vettori | Raccordo fisso da 3 px | Scelta nominale fissata |
| --- | ---: | ---: | ---: | ---: |
| Mediane dei tasselli | 40 | 36 | 27 | 34 |
| Residui direzionali delle ancore | 30 | 26 | 17 | 22 |

Per i vettori direzionali, la mediana del massimo residuo al bordo per caso è 243 e−/s con raccordo fisso e 251 e−/s con scelta nominale, contro 399 e−/s della somma diretta. In 14 dei 30 casi almeno un vettore avrebbe cambiato la scelta ricalcolata. Il protocollo descrive sensibilità su vettori misurati, con copertura condizionata alle configurazioni esaminate. SATURATION_BLEND/4 resta aperto.

Eseguire `verifica.py` con la radice dei pacchetti ACS, `protocollo.json` e un nuovo rapporto. Gli ingressi includono il rapporto astrometrico dei residui pubblicato in `161c0db29d4262bbadd9b25ab493f31626369f1f`. Le repliche sono identiche.