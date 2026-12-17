# BKL-046 · Confronto ACS con la fibra GIRAFFE t30

Le due visite ACS sono campionate in una fibra circolare di diametro 1,20″, al centro dello spettro ESO t30. Sono simulate tre larghezze gaussiane aggiuntive, cinque posizionamenti entro 0,25″, due riferimenti astrometrici e tre velocità di modello. Tutti i 180 casi raggiungono almeno il 98% di copertura comune delle quattro bande.

A 299 km/s e con le correzioni astrometriche Gaia, il rapporto [N II] 6583/Hα stimato da ACS varia da 0,0034 a 0,0130 nella visita 01 e da 0,0959 a 0,1054 nella visita 02. Il rapporto strumentale misurato nei conteggi GIRAFFE è circa 0,0364. Variare il seeing aggiunto da 0,6″ a 1,4″ e il puntamento di 0,25″ nelle direzioni testate lascia disgiunti gli intervalli delle due visite. A 325 km/s la visita 01 produce valori negativi del rapporto in alcuni scenari, mantenuti nel risultato come diagnosi del modello.

Il confronto è appaiato sulla fibra t30, esterna al cerchio scientifico di N11B. Il FITS GIRAFFE è marcato UNCALIBRATED, quindi il rapporto nei conteggi resta un riferimento strumentale. Le visite e lo spettro non sono usati come calibrazioni assolute. [Prodotto ESO t30](https://archive.eso.org/datalink/links?ID=ivo://eso.org/ID?ADP.2019-01-31T23:53:46.422).

Per riprodurre, usare verifica.py con directory di uscita, runtime Astropy/NumPy, directory SciPy e radice dell'archivio. I mosaici originali, le passabande, il FITS ESO e i riferimenti astrometrici sono riletti per impronta. Nessuna prova nativa eseguita.