# BKL-051 F06 — Capacità per prodotti, custodia e swap

Il modello del piano a cinque frame richiede **3.376.300.032 byte** su O:, inclusi due esemplari dei prodotti e del protocollo, metadati e 1 GiB di margine. La stessa soglia è applicata dal codice verificato sia in PREPARE sia prima di START. Non riserva spazio e non impone un limite a scratch o log nativi.

| Destinazione | Riscontro su DSG-Shared |
| --- | --- |
| O:, lavoro e copia di custodia locale | 4.159.275.008 byte liberi prima della prova, 782.974.976 byte oltre la soglia |
| C:, directory swap configurata nel profilo PixInsight | 96.541.900.800 byte liberi |
| Condivisione dedicata dell'archivio fisico K | 5.584.811.937.792 byte liberi dal guest via UNC |
| Lettera K: del guest | Circa 256 MiB totali, percorso distinto dalla condivisione fisica |

In due repliche su O: sono stati scritti due file sintetici della dimensione grezza delle mappe Float64 previste (47.554.560 byte ciascuno) e le rispettive copie. I quattro file, 190.218.240 byte, sono stati riletti per hash e rimossi dal solo temporaneo della prova. Lo spazio durante la scrittura è rimasto a 3.969.056.768 byte. La configurazione swap e il record attivo R4 non sono cambiati.

Il riscontro documenta il volume disponibile al momento della misura e la scrittura di prodotti sintetici di dimensione nominale. Il picco di scratch, log e archiviazione effettiva rimane da misurare durante una prova ammessa. Nessun avvio di PixInsight o richiesta di ammissione.
