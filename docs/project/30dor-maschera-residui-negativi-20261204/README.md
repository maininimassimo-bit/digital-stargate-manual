# 30 Doradus · Sovrapposizione fra residui stellari negativi e contrasto diffuso

Il controllo usa le 18 stelle distinte per cui un residuo negativo nelle tessere DeMCELS supera tutti i controlli locali. Riproduce esattamente il confronto storico fra DeMCELS e le mappe di riga ricostruite dalle pose brevi MUSE. Conserva maschera comune e criterio del 50% di copertura. [Individuazione dei residui](../30dor-residui-stellari-firmati-20261204/README.md)

La distanza minima dai campioni effettivamente usati è 41,20″ in apertura e 39,11″ nell’anello. Esclusioni aggiuntive di raggio 0,75″, 1,0″, 1,5″ e 2,1″ attorno alle 18 stelle non rimuovono campioni e lasciano invariati tutti i valori di contrasto nei 44 casi. La replica produce lo stesso rapporto byte per byte.

Il test delimita il contributo diretto dei residui individuati a queste aperture. Resta aperto l’effetto di sorgenti più deboli o non incluse nel campione e di strutture del fondo più estese. Il calcolo non qualifica una PSF comune e non chiude i criteri sul fondo diffuso.

Per ripeterlo usare verifica.py con una directory nuova, il runtime Python 3.12 con NumPy e Astropy, la directory con SciPy e la radice dell’archivio coordinatore. Lo script controlla le impronte del confronto storico, del catalogo Gaia adottato e del rapporto sui residui.