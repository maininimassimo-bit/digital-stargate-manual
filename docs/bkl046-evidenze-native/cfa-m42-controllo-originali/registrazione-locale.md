# M42 · Controllo della registrazione per regione

Per le 16 pose scientifiche CR2 di M42 sono stati verificati gli hash originali e misurati gli spostamenti di quattro riquadri verdi rispetto alla prima posa. La correlazione di fase è eseguita sulla griglia dei verdi senza ricampionare il mosaico. Risoluzione 2 pixel del sensore, ricerca fino a ±96 pixel per asse, esclusione dei picchi sul bordo e rapporto richiesto di almeno 1,5 tra il massimo e il secondo picco fuori dal suo intorno. Il controllo con uno spostamento noto recupera entrambi gli assi con il segno atteso.

Nessuna delle 15 pose successive ha superato il requisito di una traslazione comune, fissato a tre regioni valide entro 2 pixel per asse. Le due regioni a coordinata verticale 740 hanno entrambe superato il criterio locale di separazione del picco in tutte le pose. Tra quelle due regioni la differenza verticale cresce da 2 a 20 pixel del sensore. All'ultima posa gli spostamenti in ordine (riga, colonna) sono (−40, +38) e (−20, +32) pixel. La soglia locale descrive la separazione spettrale del picco e non è una stima dell'incertezza astrometrica.

Per usare tutte le pose in un confronto fotometrico o di Drizzle serve una registrazione verificata con sorgenti distribuite sul campo e residui su sorgenti escluse dal fit. I risultati restano compatibili con più cause, comprese deformazione di campo o rotazione. Restano aperte la calibrazione del dataset e l'evidenza nativa PixInsight.

[Riscontro numerico](riscontro-spostamenti.json) · [Verificatore](verifica-spostamenti.py)