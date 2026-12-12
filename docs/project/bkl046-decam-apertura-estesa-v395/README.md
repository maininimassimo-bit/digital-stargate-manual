# BKL-046. Prova DECam con aperture fino a 12 pixel v395

Il calcolo rilegge i FITS SCI e DQ delle quattro coppie DECam, con le coordinate Gaia e i riferimenti SkyMapper di v392. Riproduce il valore a cinque pixel di ogni banda e l'associazione esatta delle esposizioni. Ripete la misura con raggi fino a 12 pixel e due annuli di fondo più esterni. Registra le astensioni dovute a pixel non qualificati.

A 12 pixel restano tre stelle per campo e per confronto. Il contrasto nelle mediane g−r, NGC 253 meno NGC 1291, varia tra 1,256 e 1,315 mag. Sullo stesso sottoinsieme il cambio combinato di apertura e fondo riduce il contrasto di al massimo 0,158 mag. La perdita di flusso entro le aperture esplorate spiega soltanto una parte del contrasto in questo campione.

La prova non stima il flusso ad apertura infinita e non separa tutte le cause strumentali o fotometriche. Le visite condividono stelle. Astropy ha segnalato un keyword non standard in quattro header FITS. Le identità e i valori fotometrici verificati coincidono con i riferimenti congelati. Le repliche sono identiche. Nessun avvio PixInsight e nessuna chiusura scientifica.