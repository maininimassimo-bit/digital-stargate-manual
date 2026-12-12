# BKL-046 · SMP31 · Valori grezzi N6 delle due pose recuperate

I prodotti grezzi DECam 810107 e 810113 sono identificati
dall'archivio NOIRLab. Il ritaglio verificato contiene l'header
primario e l'HDU grezzo 39, CCD 37 N6. Il CCD delle immagini
calibrate è invece all'HDU 37. Le due versioni calibrate
req e vx sono accoppiate alla rispettiva maschera e riportate
alle coordinate fisiche del medesimo CCD grezzo. La correlazione
sulle ali pulite supera 0,999 nel caso allineato e quella
dei quattro spostamenti di un pixel.

| Posa | Durata | Picco grezzo amplificatore A | Frazione di SATURATA | Pixel alla soglia o oltre entro 1,5″ |
| --- | ---: | ---: | ---: | ---: |
| 810107 | 30 s | 8.501 ADU | 18,38% | 0 |
| 810113 | 800 s | 51.434 ADU | 111,21% | 38/102 |

La soglia dichiarata per l'amplificatore A è 46.251 ADU.
Tutti i 38 pixel grezzi alla soglia o oltre sono marcati
DQ3 o DQ4 in entrambe le versioni calibrate. I picchi
calibrati differiscono tra le versioni pur usando gli stessi
valori grezzi. La verifica stabilisce che la saturazione
è osservabile nel dato grezzo della posa da 800 s. Non
qualifica la linearità assoluta sotto soglia.

I ritagli FITS e i rapporti sono conservati su H:. Il replay
coincide con il rapporto SHA-256
947ec67b5d589dea0649dbefb08cd7bb65901005cf932975bb8f0aa2d43aa38d.

- [NOIRLab Astro Data Archive](https://astroarchive.noirlab.edu/)
- [Descrizione dei flag DQ DECam](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf#page=97)
