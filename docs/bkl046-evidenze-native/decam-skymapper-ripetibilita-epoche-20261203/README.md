# BKL-046 · Ripetibilità DECam e SkyMapper su Orion e M20

Riesame offline delle mediane già archiviate per sottotessera. Per ciascuna zona periferica, il centro è ricalcolato sugli stessi indici delle sottotessere mantenute, alla stessa scala angolare e con gli stessi identificativi di esposizione. Lo script verifica le quattro impronte SHA-256 e riproduce tutte le correlazioni tra strumenti del confronto precedente entro 10⁻¹².

| Campo e coppie | Centro | Periferia | Differenza appaiata |
| --- | ---: | ---: | ---: |
| Orion · tra strumenti | −0,964 | +0,857 | +1,667 |
| Orion · DECam | +0,976 | +0,964 | −0,012 |
| M20 · tra strumenti | +0,994 | +0,442 | −0,550 |
| M20 · DECam | +1,000 | +0,768 | −0,232 |
| M20 · SkyMapper | +0,986 | +0,505 | −0,480 |

Ogni valore riassume con una mediana le 3 zone di Orion o le 8 di M20. In ogni zona si calcola prima la mediana delle correlazioni di Spearman tra le 6 coppie DECam, le 4 o 8 coppie tra strumenti e, per M20, l'unica coppia SkyMapper condivisa. La differenza appaiata è la mediana delle differenze periferia meno centro per zona. Il JSON conserva ogni coefficiente, l'intervallo tra zone e gli identificativi delle esposizioni.

In Orion la ripetibilità DECam resta alta mentre l'accordo fra strumenti cambia segno. Per SkyMapper è disponibile una sola epoca condivisa fra centro e periferia. In M20 l'accordo periferico diminuisce anche entro ciascuno strumento. La correlazione periferica fra strumenti è inferiore alla minore delle due misure di ripetibilità in 7 zone su 8 e coincide nell'ottava.

Le zone condividono il campo e le coppie riutilizzano esposizioni. SkyMapper può campionare CCD diversi anche nella stessa epoca. Le misure sono descrittive e valgono sui campioni disponibili, con pixel effettivi diversi tra centro e periferia. Restano aperti il confronto con PSF e fondo controllati e la verifica indipendente su più epoche per Orion. PixInsight è rimasto chiuso e nessun criterio scientifico è stato chiuso.

## Riproduzione

Eseguire con Python 3.12 passando a `verifica.py`, nell'ordine, `diagnostica.json` da `BKL046-MARS-DECam-SkyMapper-confronto-v1`, `riscontro.json` e `riscontro-abbinato.json` da `BKL046-MARS-DECam-SkyMapper-scala-comune-v1`, `riscontro.json` da `BKL046-MARS-DECam-SkyMapper-periferia-v1` e un nuovo percorso di uscita.

