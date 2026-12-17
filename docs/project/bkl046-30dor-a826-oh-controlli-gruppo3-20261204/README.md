# BKL-046 · Controlli OH fuori da H-alfa nel campo 30 Dor A826

Quattro doppietti del gruppo 3 del catalogo ESO sono stati fissati prima della misura. Si trovano a circa 6498,73, 8344,60, 8399,17 e 8452,26 Å in aria. Il confronto usa le stesse coordinate sul rivelatore nei quattro grezzi scientifici, nella posa cielo e nella lampada. Ogni controllo ha supporto in tutte le 1.152 slice. Si confrontano due finestre attorno alla riga e due statistiche di posizione dei pixel.

| Controllo | Intervallo delle mediane dei rapporti scienza/cielo nei grezzi, per secondo | Contrasto mediano del canale nel cubo A826 | Contrasto mediano nel cubo cielo con fit proprio |
|---|---:|---:|---:|
| 6499 Å | 1,13–1,30 | +16,75 | +0,004 |
| 8345 Å | 1,10–1,21 | +171,08 | +0,417 |
| 8399 Å | 1,21–1,36 | +266,23 | −0,444 |
| 8452 Å | 1,13–1,45 | +118,34 | −0,294 |

Il rapporto usa la mediana delle coppie con indice cielo positivo. L'intervallo comprende quattro pose, due finestre e i quantili 25% e 50%. La terza posa ha il rapporto più alto in tutte le 16 combinazioni di riga, finestra e quantile. Il contrasto nelle due colonne calibrate è il canale centrale meno la media dei due canali a ±2,50 Å, in 10⁻²⁰ erg s⁻¹ cm⁻² Å⁻¹ per pixel. Nel cubo A826 tutte le riquadrature spaziali valide hanno mediana positiva ai quattro controlli. Nei ritagli SODA della posa cielo, elaborata con un fit proprio, il contrasto ha segno misto sul campo. [DataLink ESO del cubo cielo](https://archive.eso.org/datalink/links?ID=ivo%3A%2F%2Feso.org%2FID%3FADP.2016-07-14T14%3A17%3A17.849)

I risultati sono coerenti con un residuo additivo del gruppo OH su scala di campo. I controlli non identificano la quantità storica sottratta. Vicino a H-alfa il rapporto grezzo è molto maggiore, circa 21–29, e il segnale della nebulosa contribuisce alla misura. Resta da attribuire la depressione locale nel cubo, recuperando o ricostruendo gli intermedi e verificando il ricampionamento.

I file originali, i quattro ritagli e le repliche sono archiviati su H. Le due repliche dei grezzi hanno SHA-256 dd241dca0e030cde6d05b77091904cfd90cf49a6648a86bf79734597b7dd054b. Le due repliche calibrate hanno SHA-256 41ac79bfe69a6b8e5859e0fcc4b87927ed018b3f14b8394784d5ff895e747234. Nessuna prova nativa o chiusura scientifica.

[Cubo di controllo della posa cielo](../bkl046-30dor-a826-qc1-modello-cielo-20261204/README.md)
