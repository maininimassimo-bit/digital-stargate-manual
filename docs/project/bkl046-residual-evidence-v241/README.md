# BKL-046 — Replica dei riferimenti WFC3 F300X per P330E

I cinque FLC pubblici a campo intero individuati nell'inventario ESA appartengono alla stessa visita HST 15988-54. P330E cade su UVIS2 in tutte le pose. I quattro FITS aggiuntivi sono stati scaricati dal bucket pubblico STScI con identificatore di versione, confrontati con la dimensione e l'MD5 del bucket e conservati con SHA-256 su K: e H:.

Con il protocollo per singola esposizione già congelato, nessuna delle sette sorgenti Gaia candidate su UVIS2 produce un centro accettato. Il massimo SNR con supporto DQ completo è 14,29, con soglia 15. La sorgente 1312054922007312000 ha supporto DQ incompleto in tutte le pose. La replica delle quattro misure aggiuntive è identica byte per byte. Mancano i riferimenti per stimare una trasformazione affine a esclusione singola e resta aperto il trasferimento alle visite P330E.

Una misura congiunta delle pose, con gestione esplicita di dithering, pixel marcati DQ e verifica a pose trattenute, è un protocollo scientifico distinto. Il risultato corrente non basta a stabilire la sensibilità di una misura congiunta. Zero avvii nativi e zero chiusure scientifiche.
