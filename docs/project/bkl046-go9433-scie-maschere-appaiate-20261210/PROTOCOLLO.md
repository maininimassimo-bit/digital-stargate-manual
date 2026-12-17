# GO9433 — Sovrapposizione delle maschere di saturazione

Riprodurre dai FITS i quattro componenti v468 e la trasformazione verso le pose brevi usata in v469. Proiettare tutti i pixel lunghi del componente e arrotondarli a pixel brevi. Contare le corrispondenze con bit DQ 256 nella posa breve per il singolo pixel e per un intorno da 3×3. Separare le corrispondenze con bit 4096 insieme al 256.

Applicare la stessa conta alle regioni di controllo ottenute spostando il componente proiettato di 20 pixel a sinistra e a destra sul rivelatore breve. Conservare il numero di pixel distinti e gli eventuali rifiuti per bordo. Per i picchi v469 con bit 256 verificare se sono raggiunti direttamente o entro un pixel dalla proiezione. Questi confronti misurano il legame geometrico dei flag e non stimano il flusso recuperabile o il significato fisico di ogni singolo flag.
