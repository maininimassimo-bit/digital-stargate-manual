# BKL-046 · Sensibilità della copertura geometrica MARS ai puntamenti DECam

Il controllo usa i FITS effettivi del piano DECam e il catalogo s08 fissato dal descrittore. Ricalcola le proiezioni TAN delle 363 tessere dai metadati. Riproduce il risultato nominale e trasla il reticolo da 33 × 33 punti di 60, 180 e 300 arcosecondi in otto direzioni sul cielo.

| Campo | Scenari | Punti coperti per banda | Peggior margine della migliore tessera |
| --- | ---: | ---: | ---: |
| Orione | 25 | 1.089 / 1.089 in tutte le cinque bande | 1.142,6 pixel tessera |
| M20 | 25 | 0 / 1.089 in tutte le cinque bande | Nessuna copertura |

Il confronto conferma che i due campi mantengono gli esiti geometrici opposti negli spostamenti testati. Il calcolo usa i metadati lineari e i punti campionati. La selezione delle tessere, la lettura dei pixel del catalogo e la risposta MGC restano da verificare in PixInsight dopo l'ammissione R4.

Per riprodurre, passare directory di uscita, radice dell'archivio fisico e runtime Astropy/NumPy. Il codice verifica il catalogo e i FITS con le impronte del [piano candidato](../mars-decam-ingressi-piano-20261203/), e controlla la classificazione nominale contro il [rapporto del descrittore](../mars-dr2-decam-descrittore-geometria-20261203/).
