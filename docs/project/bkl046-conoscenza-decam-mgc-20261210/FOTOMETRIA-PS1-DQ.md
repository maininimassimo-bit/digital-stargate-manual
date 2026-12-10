# BKL‑046 · Verifica della scala fotometrica DECam r con PS1 e maschera DQ

Il controllo dell’11 dicembre 2026 riguarda la posa InstCal di Orione 728257, CCD N5, da 150 s. I pixel del FITS pilota coincidono con quelli dell’estensione scientifica originale. La maschera DQ NOIRLab appartiene alla stessa posa, allo stesso filtro e allo stesso CCD. Il confronto della griglia WCS su 1.089 punti ha dato una differenza massima misurata di zero. [Archivio NOIRLab e selezione delle estensioni FITS](https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html)

La fotometria usa punti di riferimento PS1 DR2 trasformati alla banda r DECam. Le aperture hanno raggi di 1,5, 2 e 2,5 FWHM. Il controllo esclude le stelle con pixel segnalati nel nucleo o nelle aperture e usa solo i pixel validi nell’anello di cielo, con una copertura minima dell’80%. [Catalogo PS1 DR2](https://catalogs.mast.stsci.edu/docs/panstarrs.html) · [Trasformazione di colore DECaLS](https://www.legacysurvey.org/dr7/description/)

| Misura | Esito |
|---|---|
| Pixel con DQ non nullo | 238.543 su 8.376.324 |
| Tutti i vicini PS1 del catalogo acquisito | Una stella, stessa misura con e senza maschera |
| Vicini PS1 con almeno tre rilevamenti | Sei stelle, stesse misure con e senza maschera in tutte le aperture |
| Mediane del punto zero per i due gruppi del campione da sei stelle | 30,553–30,633 mag |
| Predizioni per le somme di apertura della posa | 30,491 mag per campioni integrati e 35,931 mag per la convenzione per secondo |

Il confronto favorisce i campioni integrati per questa posa e questo CCD. Il campione è piccolo, manca una correzione di apertura indipendente e il punto zero di origine può dipendere da PS1. La prova nativa dopo ammissione R4 dovrà ancora verificare le proprietà di flusso e il modello dei prodotti della stessa invocazione MGC. Lo stato della milestone resta a 25 assi aperti, sette famiglie aperte e zero chiusure scientifiche. [Qualifica del pilota](QUALIFICA-PILOTA.md)

Due esecuzioni hanno restituito file di misura identici. SHA‑256 del riscontro `80665ae904905d72f77e24ed719f5e38e396ede7caa977f9baf1cedc29ddb828`. SHA‑256 della maschera FITS `2bdf0ba31f88688d23903c0f254653181ca57ad2562f06e0778f5583870b7569`. Il fascicolo di riproduzione è archiviato in doppia copia con SHA‑256 `6d2a4c256c8bf505ae24fc5ab17bf4df6a65edcd854e04ee0a323bea168182dc`.
