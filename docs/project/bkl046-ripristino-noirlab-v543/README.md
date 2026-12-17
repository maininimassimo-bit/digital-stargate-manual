# Ripristino DECam v519 da GitHub e NOIRLab

La verifica in una directory nuova parte dal commit 298d8caa921f758bae1cbd16a4fa321875786e94. Da GitHub sono stati recuperati e verificati nove file, inclusi lo script di ricostruzione e la ricevuta di acquisizione. Il ricostruttore ha scaricato direttamente da NOIRLab sei estratti SCI e sei DQ riproducendo dimensione e SHA-256 per ciascun file. Nessuna copia FITS archiviata localmente è stata usata come ingresso.

Due esecuzioni del protocollo hanno riprodotto esattamente il JSON remoto di v519. Python, Astropy e NumPy provengono dal runtime locale della VM con le versioni registrate nel riscontro. I FITS sono recuperabili dalla fonte pubblica con la ricetta pubblicata. Questa verifica riguarda un protocollo e due fonti remote. Il trasferimento completo e il ripristino dalla sola destinazione GitHub restano aperti.

[Archivio NOIRLab](https://astroarchive.noirlab.edu/)
