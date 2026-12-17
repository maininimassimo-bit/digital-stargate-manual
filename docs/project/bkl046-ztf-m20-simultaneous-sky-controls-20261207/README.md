# BKL-046 — Fondo del 22 giugno su quadranti ZTF simultanei

La prima selezione ha cercato campi distinti sul CCD 8 entro 45 minuti da ciascuna posa M20, senza trovare controlli pubblici che soddisfacessero il protocollo. Le risposte sono conservate. Il secondo piano ha fissato come controlli i quadranti 1 dei CCD 12, 15 e 14 della stessa esposizione M20, scelti prima della lettura dei pixel. La distanza massima dei loro centri dal centro del quadrante M20 va da 1,92 a 5,33 gradi. Ogni quadrante è confrontato con sé stesso su riquadri di cielo fissi e un supporto DQ comune alla coppia. [API ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html)

| CCD, quadrante 1 | 22 giugno meno 8 luglio (DN) | 22 giugno meno 9 luglio (DN) |
| --- | ---: | ---: |
| 8, M20 | 238,70 | 235,19 |
| 12 | 236,12 | 232,32 |
| 15 | 202,10 | 197,40 |
| 14 | 198,99 | 194,43 |

Il fondo elevato appare quindi simultaneamente sui tre controlli e su M20. I rapporti fra 22 giugno e le due notti di luglio variano da 1,66 a 1,76 nei controlli. La Luna è sopra l'orizzonte il 22 giugno e sotto l'orizzonte nelle due date di luglio, secondo gli header. Il confronto non isola la causa e riguarda quadranti della stessa esposizione, con condizioni condivise.

Sono disponibili 23 dei 24 file dei controlli. Manca la maschera del CCD 15 del 19 giugno, dopo risposte HTTP 503. Quella coppia è stata esclusa. Le celle di confronto sono da 16 px con almeno l'80% di pixel DQ zero, finite e riscontrate su entrambe le immagini. Il rapporto conserva i denominatori per ogni coppia. La replica è identica byte per byte. I ritagli sono custoditi su H: e O:, mentre il pacchetto di fonti e misure è verificato su H: e K:. Nessuna prova PixInsight.
