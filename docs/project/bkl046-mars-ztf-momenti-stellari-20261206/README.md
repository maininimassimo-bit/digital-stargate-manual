# Momenti stellari ZTF e seeing nominale

Si rileggono i sedici FITS riscaricati da IRSA e si verificano nuovamente i rapporti di flusso sulle stesse stelle. Il fondo si stima con la mediana dell'anello comune da 8 a 12 pixel. Si calcola la metà della traccia della covarianza stellare a 4 e 6 pixel, dopo aver sottratto il fondo, e si ripete a 6 pixel usando soltanto intensità non negative. I momenti sono troncati e convertiti in arcosecondi quadrati con la scala WCS di ogni immagine.

| Campo ed epoca | Differenza da intestazione | Mediana empirica raggio 6 | Stelle con segno concorde |
| --- | ---: | ---: | ---: |
| Orion 2018-09-19 | -0,115 | -0,649 | 131/131 |
| Orion 2018-11-12 | +0,049 | -0,114 | 0/133 |
| Orion 2018-11-15 | -0,462 | -0,641 | 137/137 |
| M20 2018-05-08 | -0,162 | +0,626 | 0/16 |
| M20 2018-06-08 | -0,225 | -0,178 | 17/18 |
| M20 2018-06-14 | -0,203 | -0,049 | 14/18 |

Il segno della mediana resta opposto all'intestazione negli stessi due casi anche a 4 pixel o con intensità non negative a 6 pixel. La stima mediana da settori disgiunti riduce il P90 dell'errore dei momenti a 6 pixel in tutti i dodici confronti sulle metà escluse. Questa verifica riguarda la previsione del momento troncato. Restano da verificare la PSF assoluta, l'effetto sul flusso dopo l'applicazione del kernel e la trasferibilità a MARS. Nessuna prova nativa PixInsight è stata eseguita.

Riprodurre con Python 3.12.14, NumPy 2.3.5 e Astropy 7.2.0 e con i dossier del precedente test seeing. Passare alla riga di comando la radice dei dossier e un file di uscita nuovo. Due esecuzioni hanno prodotto lo stesso SHA-256 231d408c9a2f47809581bbbde2a7b2d14a9fe50809be6dba49c29d844b1a7f7b.
