# BKL-046 MARS ZTF v9 — Preparazione indipendente del permesso START

Un secondo processo rilegge l'ammissione R4, ricompila lo script e ricalcola
il comando di avvio dal profilo e dagli input fissati. Usa solo l'impronta del
token di ammissione per riprodurre lo script e mantiene aperti handle di
lettura sull'eseguibile, sui due FITS e sullo script riletto.

I casi di prova usano l'eseguibile installato e i due FITS fissati per la
sonda. Le richieste corrispondono quando i pin sono identici. Un'impronta del
token difforme viene respinta dal secondo processo. Sono confermati il
rifiuto del permesso con comando diverso e il blocco se la capacità scende
prima del lancio. La prova non avvia PixInsight e non scrive il registro
R4 di produzione.
