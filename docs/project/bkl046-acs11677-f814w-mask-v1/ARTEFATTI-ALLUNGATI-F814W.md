# BKL-046 · Estensione del controllo F814W agli artefatti allungati

Sono state selezionate 255 tracce non ripetute nelle medesime posizioni celesti in almeno due altre visite di GO‑11677. La selezione usa intensità, segnale-rumore e forma nei FITS calibrati. Le tracce contengono da 4 a 21 pixel connessi e si estendono per almeno 3 pixel lungo l'asse principale. L'algoritmo ignora in memoria il bit DQ 4096 d'archivio e non legge la nuova maschera prima di congelare la coorte. Il test riguarda segnali transitori di forma allungata con origine fisica non etichettata.

| Misura | Maschera d'archivio | Maschera ricalcolata |
| --- | ---: | ---: |
| Picchi centrali respinti | 255/255 | 255/255 |
| Pixel della traccia respinti | 2.691/2.716 | 2.684/2.716 |
| Tracce respinte interamente | 248/255 | 240/255 |
| Quota del segnale sopra il fondo compresa nei pixel respinti | 99,9120% | 99,9072% |

In confronto all'archivio, la nuova maschera respinge 4 pixel in più e ne lascia passare 11 prima respinti. Gli esiti sono appaiati per traccia e la riesecuzione conserva le stesse impronte. La fascia di picco 45–350 elettroni contiene solo 6 tracce. La copertura sui pixel periferici e sugli eventi deboli rimane un limite, così come il trasferimento ad altri campi. I FITS originali sono rimasti intatti. Nessuna chiusura scientifica viene registrata.
