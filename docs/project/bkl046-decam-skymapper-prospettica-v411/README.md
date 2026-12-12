# BKL-046 — Verifica prospettica su NGC55 e NGC300 v411

Le coppie a 90 s già fissate in v407 superano i controlli SCI/DQ e geometrici sui quattro CCD. I riquadri WCS di ogni coppia si intersecano per oltre il 99% del minore. L'appartenenza di ogni stella agli stessi CCD è verificata con entrambe le proiezioni FITS. Gli otto estratti sono archiviati su H: con impronte nel riscontro.

Si stimano gli offset dagli altri tre CCD della stessa esposizione e si valuta il quarto. La correzione solo g migliora g e g−r e mantiene r identica in tutti gli otto confronti. Anche la correzione a due bande supera i criteri su questi due nuovi campi. L'RMS r di NGC300 scende sensibilmente con l'offset r in questo campione, mentre i quattro peggioramenti osservati nel test esplorativo precedente rimangono evidenza contraria a una correzione r generalizzata.

| Campo | Stelle | RMS g grezzo (mag) | RMS g corretto (mag) | RMS r grezzo (mag) | RMS r con offset (mag) |
| --- | ---: | ---: | ---: | ---: | ---: |
| NGC55 | 68 | 0,788–0,828 | 0,094–0,104 | 0,096–0,129 | 0,071–0,105 |
| NGC300 | 130 | 1,299–1,311 | 0,081–0,105 | 0,539–0,563 | 0,065–0,087 |

Gli intervalli coprono i quattro CCD tenuti fuori a rotazione. Le repliche da FITS e query conservate sono identiche. Il primo tentativo di acquisizione SCI r di NGC300 ha ricevuto HTTP 500. Il nuovo tentativo ha recuperato lo stesso prodotto fissato, usando la cache per gli altri estratti. Astropy ha segnalato schede storiche non standard; le identità, le proiezioni e i controlli FITS richiesti hanno superato le verifiche.

La conferma riguarda la calibrazione locale con standard SkyMapper in un unico programma osservativo, su una coppia per campo. La qualifica scientifica, la ripetibilità temporale e la prova nativa restano aperte. Zero chiusure scientifiche.
