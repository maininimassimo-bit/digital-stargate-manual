# BKL-046 · Riscontro Gaia XP del colore DECam con punti zero degli header (v327)

Ho sintetizzato le magnitudini AB g e r dai coefficienti Gaia XP, con le risposte medie DECam di DES DR1. Il confronto usa le aperture da 5 pixel di v325. Per ogni posa ho riletto dai FITS i punti zero MAGZERO e MAGZPT. La loro differenza coincide entro 0,002 mag con 2,5 log10 del tempo di posa. Nessuna stella valutata è stata usata per riadattare il punto zero.

| Coppia | Stelle XP | Mediana g misurato − sintetico | Mediana r misurato − sintetico | Mediana g−r misurato − sintetico |
|---|---:|---:|---:|---:|
| NGC 1291 N27 | 6 | −1,368 | −0,011 | −1,365 |
| NGC 1291 N18 | 6 | −1,309 | +0,105 | −1,423 |
| NGC 1291 N31 | 6 | −1,354 | +0,035 | −1,385 |
| NGC 253 N25 | 0 | ND | ND | ND |

Le tre coppie riusano le stesse sei sorgenti. Senza atmosfera di riferimento la mediana del residuo g−r varia da −1,438 a −1,380 mag. L'errore formale del colore XP è 0,003–0,026 mag, assumendo indipendenza tra BP e RP e propagando congiuntamente le due passabande. Non include gli errori DECam o della scala assoluta. Gli header di NGC 1291 indicano Gaia come riferimento fotometrico, quindi la catena può condividere dipendenze con il confronto XP. NGC 253 indica PS1. Tutte le pose riportano PHOTFLAG=0, per notte non fotometrica. Le misure usano un'apertura locale, senza correzione alla magnitudine totale.

Per queste pose, l'uso diretto del punto zero degli header non fornisce un colore assoluto verificato. Il risultato non identifica la causa dello scarto in g. Per localizzarla servono la ricostruzione della calibrazione della posa e un catalogo esterno indipendente nella banda appropriata. Replica identica byte per byte. Sette famiglie scientifiche restano incomplete.

Fonti per curve e convenzioni: [DES DR1](https://doi.org/10.3847/1538-4365/aae9f0), [NOIRLab Data Handbook](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf), [Gaia XP continuo](https://doi.org/10.17876/gaia/dr.3/53). I dati ESA Gaia sono elaborati dal DPAC e distribuiti tramite Gaia@AIP.
