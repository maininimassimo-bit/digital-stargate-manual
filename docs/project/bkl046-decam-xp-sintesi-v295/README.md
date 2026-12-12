# BKL-046 — Confronto fotometrico relativo Gaia XP e DECam r

Sei sorgenti di NGC 1291 hanno coefficienti Gaia XP continui e misure valide in tutte le pose. Il calcolo usa le basi GaiaXPy già verificate su GD71 e GD153, la risposta media DECam r DES DR1 e un'apertura di raggio 5 pixel. Per ogni sorgente e visita, la scala relativa viene stimata sulle altre cinque sorgenti.

| CCD | Mediana del residuo assoluto con atmosfera DES | Massimo | Mediana con sola risposta strumentale |
| --- | ---: | ---: | ---: |
| N27 | 0,0135 mag | 0,0200 mag | 0,0136 mag |
| N18 | 0,0174 mag | 0,0354 mag | 0,0232 mag |
| N31 | 0,0038 mag | 0,0223 mag | 0,0075 mag |

Il limite superiore dell'incertezza formale Gaia sui singoli flussi convertiti in magnitudini varia da 0,0032 a 0,0123 mag. Include il limite per la covarianza BP/RP ignota con le marginali fissate. I residui includono anche gli effetti della misura DECam e della stima della scala. Il rapporto non stima un'incertezza combinata, un punto zero assoluto o una precisione su un campo indipendente. NGC 253 resta senza riferimenti XP nel campione fissato.

La replica è identica byte per byte. I coefficienti della missione ESA Gaia sono elaborati da Gaia DPAC con finanziamento delle istituzioni nazionali aderenti e distribuiti tramite Gaia@AIP. [Gaia XP continuo](https://doi.org/10.17876/gaia/dr.3/53) · [DES DR1](https://doi.org/10.3847/1538-4365/aae9f0)
