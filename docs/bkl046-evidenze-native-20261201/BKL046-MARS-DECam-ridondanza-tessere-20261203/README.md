# BKL-046 · Ridondanza geometrica MARS sui campi DECam

Il controllo usa il catalogo s08 e i due FITS DECam con le impronte del piano. Su DSG-Shared ha riprodotto copertura e margini del controllo precedente per ciascuna delle cinque bande, sulle due griglie da 1.089 punti e nei 25 scenari di puntamento fino a 300 arcosecondi per campo.

| Campo | Punti coperti da almeno due tessere per banda, in ciascuno scenario | Perdita massima di punti rimuovendo una tessera per banda |
| --- | ---: | ---: |
| Orione | 1.089 | 0 |
| M20 | 0 | 0, con nessuna copertura iniziale |

Per Orione, la copertura campionata continua anche dopo l'esclusione di una singola tessera per banda. M20 rimane il controllo negativo di copertura. Il calcolo usa i contorni rettangolari proiettati. Restano da verificare i pixel effettivi del catalogo, le maschere, la selezione delle tessere e la risposta MGC in PixInsight. Nessuna prova nativa è stata richiesta in questo controllo.

Per riprodurre, passare a verifica.py una directory di uscita esistente senza riscontro.json, la radice dell'archivio fisico e la directory con Astropy e NumPy. Lo script rilegge le impronte di catalogo, FITS e riferimenti prima del calcolo.