# BKL-046 · Intervalli dichiarati delle tessere MARS s08

Verifica offline sullo stesso file del piano DECam, con lettura integrale per il controllo SHA-256. I metadati dichiarano 363 tessere univoche in cinque bande. Assumendo come origine degli offset il primo byte dopo l'XML, i 363 intervalli occupano esattamente i 1.758.630.496 byte restanti, senza buchi o sovrapposizioni. Tutte le dimensioni non compresse dichiarate corrispondono a larghezza per altezza del livello sottocampionato per quattro byte.

Cinque controlli sintetici hanno verificato il rifiuto di un buco, una sovrapposizione, una lunghezza nulla, un intervallo oltre fine file e una coda non referenziata. L'esito riguarda i metadati e la corrispondenza con l'impronta fissata. I dati sono dichiarati cifrati e la lettura delle tessere da PixInsight resta da provare.

Eseguire verifica.py con Python 3.12 passando piano-candidato.json da BKL046-MARS-DECam-ingressi-piano-20261203 e un percorso di uscita nuovo.