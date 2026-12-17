# BKL-046 · ZTF Orione · Calibrazione affine rispetto a PS1

Si verificano 79 stelle comuni, quattro visite e 16 combinazioni visita/partizione per strategia. La correzione è stimata sulle sole stelle di calibrazione: mediana scalare, media scalare e piano spaziale ai minimi quadrati. La media scalare permette di isolare il contributo dei termini spaziali a parità di funzione obiettivo. L'analisi riproduce esattamente i 32 scarti mediani assoluti PS1 del controllo scalare per semipiani.

Sulle stelle intercalate il piano migliora la mediana dell'errore rispetto alla media scalare in 10/16 e 11/16 confronti con PSF empirica e gaussiana. Rispetto alla mediana scalare il piano migliora in 6/16 confronti per entrambe le PSF. Il 90º percentile migliora in 6/16 e 8/16. Rispetto alla mediana scalare le differenze mediane degli errori sono +0,00094 e +0,00204 mag per la mediana, +0,00211 e +0,00016 mag per il 90º percentile. Il controllo favorisce il mantenimento della mediana scalare come riferimento operativo del confronto successivo.

L'allineamento è relativo al catalogo PS1. Le partizioni riusano immagini e stelle. Termini di colore, ulteriori campi e il confronto con PixInsight restano aperti.

Riproduzione dall'archivio H/K: python -I -S -B confronta-ps1.py fonti riscontro-riprodotto.json. Due esecuzioni hanno prodotto byte identici. Le quattro fonti sono identificate dalle impronte nel rapporto.