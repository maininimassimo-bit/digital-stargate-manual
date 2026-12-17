# BKL-046 · Raccordo tra pubblicazione v571 e corpus v600

La capsula v571 e le ricevute del publisher fissano 35 oggetti distinti. Di questi, 29 si recuperano dal corpus v600. Sono stati riletti 17 contenitori e verificati per SHA-256 sia i contenitori sia i byte degli oggetti estratti. Il confronto include l’intero JSON v1.146 di 1.153.824.341 byte.

I sei oggetti fuori dal corpus v600 sono stati recuperati con le impronte originali. Due provengono dalla capsula v571. Gli altri sono il file di avvio, la ricevuta terminale, il log e lo script wrapper originale del publisher. Il percorso del wrapper è stato risolto sull’archivio fisico H: partendo dalla ricevuta di avvio. Il publisher non è stato eseguito.

Il supplemento contiene soltanto i sei oggetti necessari per ricostruire il perimetro combinato dal corpus locale. È stato verificato byte per byte e copiato su H: e K:. Su GitHub sono pubblicati il riscontro e il verificatore. La consegna integrale resta da verificare mediante rilettura remota e accertamento del perimetro di distribuzione.

Riproduzione con Python 3.12. Passare a verifica.py una cartella di uscita vuota, la radice O: dei rapporti e del corpus, la radice dell’archivio coordinatore H: e la radice fisica della cartella Codex su H:. Il programma legge le copie già archiviate e non usa la rete.
