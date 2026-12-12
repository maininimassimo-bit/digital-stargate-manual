# BKL-051 | Preflight F06 con capacità ripristinata

Su DSG-Shared, la compressione NTFS di due dischi di collaudo conclusi ha recuperato complessivamente 3.178.897.408 byte. Ciascun file mantiene percorso, identificativo NTFS, dimensione logica e SHA-256. Le copie di custodia verificate sono su H:. Il volume O: disponeva di 4.187.938.816 byte prima del preflight, a fronte di 3.376.300.032 byte richiesti dalla funzione originale. Dopo la prova rimanevano 4.185.477.120 byte.

Il collaudo ha usato il Node e il Python verificati, il driver congelato di 125 moduli, un registro isolato, processi testimone reali e quattro chiavi effimere. Il grant per un piano diverso è stato respinto. Con il grant esatto, PREPARE ha raggiunto lo stato STAGED_NO_START_GRANT con cinque handle sugli ingressi. EXIT ha raggiunto RELEASED_NO_START con zero handle. L’impronta del record R4 canonico e l’inventario dei processi PixInsight coincidevano prima e dopo.

L’esito qualifica il ramo positivo del preflight sul volume. La stima di spazio riguarda la preparazione e lascia fuori scratch e log nativi senza limite. La qualifica grafica e le ricevute operative della candidata di produzione restano necessarie. [Riproduzione del preflight e controlli](../BKL051-F06-PREPARE-runtime-corrente-20261203/README.md)
