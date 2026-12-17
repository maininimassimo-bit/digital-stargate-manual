# GO9433 — Sensibilità al fondo delle scie di saturazione

Riprodurre dai FITS i quattro componenti congelati con bit DQ 256 sul chip intero e la diagnosi precedente dei flag misti. Usare le stesse finestre di fondo, distanti 7 e 10 pixel dal componente. Per ogni riga richiedere almeno metà dei pixel DQ zero in ciascun fianco. Conservare separatamente il fondo dato dalla mediana dei due fianchi uniti, la mediana di ciascun fianco e l'interpolazione lineare fra le mediane.

Applicare la stessa mappa PAM congelata e confrontare i conteggi registrati per i soli pixel DQ 256, per i pixel a flag misti e per la loro somma. Conservare ogni rifiuto per copertura e la stessa coorte. Le differenze quantificano la sensibilità dei conteggi registrati alla stima di fondo. I pixel saturi e il flusso stellare non misurato restano fuori da una calibrazione di recupero.
