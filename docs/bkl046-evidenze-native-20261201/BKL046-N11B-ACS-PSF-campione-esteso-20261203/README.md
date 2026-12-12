# BKL-046 · Estensione della ricerca di sorgenti PSF su N11B

Con gli stessi FITS ACS, la stessa registrazione e le stesse soglie di peso, centro, forma e residuo del fit, sono stati ricalcolati i 300 picchi F550M più forti tra i 357 picchi positivi. Il calcolo riproduce i primi 50 candidati originali, comprese le accettazioni e le larghezze.

| Posizione nella lista dei picchi | Candidati | Sorgenti accettate in tutte le otto immagini |
|---|---:|---:|
| 1–50 | 50 | 2 |
| 51–100 | 50 | 0 |
| 101–200 | 100 | 0 |
| 201–300 | 100 | 0 |

Le sole sorgenti comuni sono ancora i picchi 4 e 7. Le accettazioni F658N restano 10 e 8 nelle due visite. Estendere al campione testato la selezione sul solo F550M aggiunge misure in altre bande ma lascia invariato il campione comune. Restano da verificare una selezione indipendente per banda o da catalogo e l'effetto sul kernel, inclusa la saturazione. Gli ultimi 57 picchi positivi sono fuori dall'intervallo esaminato.

Per riprodurre, passare a verifica.py una nuova directory di uscita, il runtime Astropy/NumPy, la directory SciPy e la radice dell'archivio fisico. Nessuna prova nativa eseguita.