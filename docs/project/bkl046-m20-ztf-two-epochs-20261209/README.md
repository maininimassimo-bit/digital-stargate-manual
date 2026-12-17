# BKL-046 — supporto del centro di M20 in due epoche ZTF

Il confronto usa due pose ZTF r sul centro catalografico della Trifida, 9 maggio e 6 giugno 2025, entrambe del campo 1324, CCD 3 e quadrante 1. Verifica gli SHA-256 dei FITS e usa per ciascuna epoca quattro pixel vicini finiti e una maschera che ammette i due soli bit di rilevamento sorgente. Per i ritagli di giugno, di dimensioni diverse, le coordinate dei FITS scienza e maschera coincidono dopo una traslazione intera. Le due pose sono distinte nel tempo e condividono il rivelatore. [Primo controllo sul centro reale](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/61bea937cf350da209bd380f1936643d9f6ccfb1)

| Semilato del reticolo | Maggio | Giugno | Validi in entrambe | Validi in almeno una |
| --- | ---: | ---: | ---: | ---: |
| 60″ | 16.641 | 16.641 | 16.641 | 16.641 |
| 300″ | 16.555 | 16.569 | 16.546 | 16.578 |
| 450″ | 16.515 | 16.536 | 16.506 | 16.545 |

Ogni reticolo ha 16.641 punti. A ±450″ la seconda posa recupera 30 lacune della prima e 96 persistono nella coppia. Le altre tre date tentate hanno restituito HTTP 503 per immagine e maschera durante questa acquisizione. La prossima verifica di copertura richiede un altro quadrante o rivelatore per esaminare le lacune condivise. Per confrontare luminosità e fondo servono zeropoint, PSF e criteri sul fondo per entrambe le immagini.

Il risultato riguarda geometria, finitezza e DQ. Zero esecuzioni native e zero chiusure scientifiche. Le evidenze FITS sono archiviate su H: e K:.
