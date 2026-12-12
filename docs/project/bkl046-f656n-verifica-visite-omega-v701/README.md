# BKL-046 · Verifica esterna F656N su Omega Centauri v701

Il protocollo è stato fissato dopo il controllo degli header e prima di esaminare i pixel dei nuovi FITS. Individua una coppia tra visite disgiunte del 2015 e del 2026 e un controllo interno alla visita del luglio 2026. Le quattro pose sono FLC F656N da 350 secondi, UVIS senza sottofinestra e correzione CTE completata. I file completi sono verificati per SHA-256 e coincidono nei primi 57.600 byte con gli header già acquisiti. [Archivio HST MAST](https://archive.stsci.edu/missions-and-data/hst)

| Coppia | Programmi HST | Sorgenti comuni ammissibili |
| --- | --- | ---: |
| 2015-03-07 / 2026-01-17 | 14031 / 17693 | 3 |
| 2026-07-29, due pose | 17974 | 0 |

Il catalogo Gaia del campo lascia 363 candidate dopo il controllo di qualità, luminosità e isolamento. Applicando sul chip 2 il criterio fotometrico v699 a tre pixel, le quattro pose danno rispettivamente 4, 4, 3 e 1 sorgenti ammissibili. Per la coppia tra visite tre sorgenti sono comuni, una nella regione di stima e due in verifica. La coppia di luglio non ha sorgenti comuni ammissibili. Il protocollo richiede almeno 20 misure nella stima e nella verifica. Entrambi gli esiti restano campioni insufficienti e la copertura degli intervalli congelati a NGC 1850 non viene stimata. [Modelli congelati v700](../bkl046-ngc1850-f656n-incertezza-relativa-v700/README.md)

Il risultato conserva una verifica di fattibilità a condizioni stabili. La scelta successiva deve verificare prima la copertura comune e la densità di sorgenti isolate in una coorte diversa. Il censimento v666 identifica 30 Doradus come candidato a più date, da qualificare per geometria, disponibilità e fondo diffuso. Nessuna prova nativa e nessuna chiusura scientifica BKL-046.

## Riproduzione

Passare a verifica-visite.py la radice dell'archivio BKL-046, la directory v701 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. I FITS completi restano su H:, indicati con percorsi relativi e impronte nel manifesto. Due esecuzioni hanno prodotto JSON identici.
