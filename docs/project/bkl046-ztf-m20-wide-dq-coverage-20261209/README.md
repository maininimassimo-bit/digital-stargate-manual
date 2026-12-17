# BKL-046 — Copertura del fondo ZTF in M20 a 1800 arcsec

Il test rilegge gli otto ritagli originali a 1000 arcsec e gli otto ritagli estesi a 1800 arcsec delle stesse quattro visite CCD08 Q1. Verifica gli SHA-256, le posizioni sul rivelatore, i metadati e l’uguaglianza pixel per pixel sia delle immagini sia delle maschere sul ritaglio originale. La riproduzione del risultato a 1000 arcsec è esatta.

| Criterio sul reticolo da 64 px | 1000 arcsec | 1800 arcsec |
| --- | ---: | ---: |
| Celle interamente coperte in tutte le visite | 168 | 624 |
| Celle con almeno 80% di pixel finiti comuni | 168 | 624 |
| Almeno 80% di pixel validi in ogni singola visita | 21 | 120 |
| Almeno 80% degli stessi pixel validi in tutte e quattro le visite | 0 | 0 |
| Celle valide con soglia esplorativa del 60% | 7 | 42 |

A 1800 arcsec, il massimo valore della frazione valida comune in una cella è 74,51%. Le sei coppie di visite conservano da 22 a 39 celle a soglia 80%. Nessuna tripletta ne conserva più di tre. Il valore DQ 2 è il valore di maschera non nullo più frequente in tutte e quattro le visite. Il confronto che applica l’80% a ogni visita separatamente è soltanto diagnostico, perché include pixel differenti tra visite.

L’ampliamento aumenta la copertura geometrica, ma il criterio predeterminato resta insoddisfatto a causa dell’intersezione delle maschere. Anche il massimo esplorativo di 42 celle resta inferiore al minimo di 128 del protocollo. Il modello non viene stimato su M20. Per la prossima coorte va verificata in anticipo l’intersezione DQ a livello di pixel. Le quattro visite di Orione restano l’unico confronto primario per questo protocollo.

Per riprodurre, eseguire `misura.py` passando la radice dell’archivio H:, le directory della prova Orione/M20 e del Cigno, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `aebb2dedff5d729593e52e54c5324f93b157b9bcd8478931dbf3a1c0de61d54e`. Nessun avvio di PixInsight o chiusura scientifica.
