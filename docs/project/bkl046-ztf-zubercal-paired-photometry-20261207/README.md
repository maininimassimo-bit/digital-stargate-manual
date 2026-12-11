# BKL-046 — Controllo fotometrico ZTF/Zubercal su Orion e M20

Il confronto usa quattro pose per campo del CCD 8, quadrante 1, filtro r. Per ogni campo si usa una tessera Zubercal scelta dalla posizione centrale del ritaglio. Gli otto cataloghi PSF originari sono associati tramite identificativo della posa, campo, canale e data. Gli abbinamenti tra cataloghi richiedono un'unica sorgente entro 0,8 secondi d'arco e nessun riuso di una sorgente originale. La selezione Zubercal usa il tempo di centro esposizione con correzione di tempo di volo baricentrica e verifica il residuo temporale risultante. I residui mediani degli abbinamenti restano entro 0,008 secondi. I confronti temporali usano solo oggetti condivisi nella stessa cella della griglia 4 × 4.

Le magnitudini di archivio usano la magnitudine strumentale più MAGZP. Nessun termine di colore per stella viene ricostruito. La selezione richiede magnitudine Zubercal 15–18, flag di sorgente zero e incertezze positive fino a 0,05 mag in entrambi i cataloghi. Le differenze temporali sono appaiate per identificativo PS1 e calcolate separatamente per le due calibrazioni.

| Campo | Oggetti comuni per coppia | P90 assoluto centrato, archivio, mmag | Zubercal, mmag |
| --- | ---: | ---: | ---: |
| Orion | 363–459 | 42,0–48,2 | 40,4–45,7 |
| M20 | 2146–2384 | 45,0–59,0 | 44,6–59,8 |

Su M20, fra il 22 giugno e l'8 luglio, la differenza mediana passa da −34,17 a −8,10 mmag per 2158 stelle. Nella stessa coppia il P90 centrato passa da 58,00 a 56,83 mmag. Sulle dodici coppie la ricalibrazione riduce il valore assoluto della mediana in undici casi. Il P90 centrato scende in sette casi e aumenta negli altri cinque.

Zubercal ricalibra le stesse detezioni ZTF. Il confronto misura le differenze fra prodotti fotometrici e controlla la stabilità del risultato sulle stelle appaiate. Non acquisisce fotoni indipendenti e non ricostruisce il FITS dello starflat 28025, né attribuisce i residui a un unico termine di calibrazione. [Descrizione e colonne Zubercal](https://irsa.ipac.caltech.edu/data/ZTF/zubercal/overview.pdf#page=19) · [Cataloghi PSF ZTF](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/dr06/src/dr06.html#8-file-based-products-in-archive)

Le due tessere e gli otto cataloghi sono vincolati per dimensione e SHA-256. La tessera M20 è stata acquisita anche in 26 segmenti HTTP, con Content-Range ed ETag verificati. La seconda acquisizione ha riprodotto il file intero. Il runtime PyArrow 19.0.1 è isolato e vincolato al wheel di PyPI. Per ripetere da DSG-Shared, estrarre il wheel verificato nella sottocartella runtime, poi passare a misura.py la radice con inputs e ricevute, il percorso d'uscita e retry-cataloghi-final.json. Due esecuzioni hanno prodotto gli stessi byte. [Wheel PyPI](https://pypi.org/project/pyarrow/19.0.1/)
