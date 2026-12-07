# BKL-046 · Centro stellare libero nella fotometria di Orione ZTF

Il confronto conserva 80 e 79 stelle appaiate nelle due coppie, gli stessi pixel e il fondo affine. Per ogni profilo e visita il fit riottimizza il centro su una griglia fino a 0,6 pixel per asse, con passo 0,2 pixel. Sono riprodotte esattamente tutte le magnitudini precedenti a centro fissato.

Nella prima coppia lo scarto mediano gaussiano fra visite scende da 0,231 a 0,226 mag, quello empirico da 0,046 a 0,041 mag. Nella stessa coppia la dispersione centrata mediana passa da 0,037 a 0,039 mag per la gaussiana e da 0,046 a 0,043 mag per l'empirica. Nella seconda le variazioni di dispersione sono inferiori a 0,002 mag. Raggiungono il bordo della griglia cinque fit gaussiani e sei empirici nella prima coppia, nessuno nella seconda. Tutti i flussi rimangono positivi.

Lo scarto di scala della gaussiana persiste dopo il ricentraggio nel dominio studiato. La prova non separa tutte le cause di scala e lascia aperti astrometria assoluta, estensione delle regioni e prova nativa.

Riprodurre con Python 3.12 e OPENBLAS_NUM_THREADS=1, passando a centro.py la cartella fonti dell'archivio BKL046-ZTF-Orion-Poisson-GLS-20261207 e il riscontro.json dello studio BKL046-ZTF-Orion-PSF-Stelle-Reali-20261207. Due esecuzioni hanno prodotto lo stesso JSON.