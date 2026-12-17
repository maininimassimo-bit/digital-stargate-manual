# BKL-046 · Custodia Gaia per il descrittore MARS v343

La verifica in DSG-Shared usa il descrittore v343, il suo rapporto materiali e il modulo di custodia fissati per SHA-256. I quattro file Gaia DR3/SP reali sono riletti interamente dagli handle originali. Dimensioni e impronte coincidono con il descrittore e la riapertura di ogni percorso conferma l’identità dell’handle. Una richiesta di apertura in scrittura riceve Win32 32 per ciascun file mentre la custodia è attiva. Nessun byte del catalogo viene modificato.

La perdita dello scope simulata ferma la consegna dei percorsi al produttore. L’autorità del test è simulata. Lo slot isolato 221 resta da attestare nel launcher e la chiamata effettiva di configurazione Gaia resta da qualificare nella sessione ammessa. Nessun avvio PixInsight o scrittura nel registro R4.

Per riprodurre usare verifica.py con il modulo di custodia, il pacchetto con le dipendenze Win32 fissate, il descrittore v343, il rapporto materiali e un percorso di output assente. [Geometria MARS degli ingressi del descrittore](../mars-dr2-decam-descrittore-geometria-20261203/README.md)
