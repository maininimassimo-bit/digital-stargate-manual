# BKL-051 F06 · Localizzazione dell'anomalia CAL-074 nei bias storici M51

Sono stati riletti i dieci XISF bias originali del gruppo CAL-SERIES-00. L'analisi usa quattro origini di blocchi disgiunti da 64×64 pixel e tutte le 45 coppie degli stessi dieci frame. I nove confronti che includono CAL-074 hanno un RMS mediano delle differenze fra blocchi da 3,405 a 4,180 ADU. Gli altri 36 confronti vanno da 0,461 a 1,035 ADU. CAL-074 si discosta anche dalla mediana degli otto bias esclusi dalla coppia inizialmente anomala.

Nel confronto con tale mediana, alla griglia con origine (0,0), le medie per riga dei blocchi spiegano circa il 99% della variazione spaziale centrata di CAL-074. Nella differenza CAL-074 meno CAL-075, la mediana delle prime 64 righe è 16,63 ADU sopra la media del frame. La mediana delle ultime 64 è 3,39 ADU sotto. Sottraendo a scopo diagnostico il contributo medio di ogni riga osservato in quella stessa differenza, il rapporto di varianza a 64×64 rispetto all'indipendenza scende da 80,4–112,2 a 0,66–0,75. Per questo confronto il denominatore è calcolato sul frame intero. I due header riportano la stessa temperatura CCD e la stessa durata.

L'anomalia segue CAL-074 ed è dominata da una struttura coerente per riga. I dati non identificano la causa strumentale. La sottrazione diagnostica usa la stessa immagine misurata e quindi non qualifica una correzione di produzione. Le 45 coppie riusano frame. Restano da verificare la ripetibilità e il comportamento durante acquisizioni controllate.

Due repliche sul K fisico hanno prodotto lo stesso SHA-256, 758780FF6B855949307E7CA856E1A351560335B0511AFD1366FEF0520CA6298D. Nessun originale è stato modificato e nessuna nuova prova PixInsight è stata eseguita.
