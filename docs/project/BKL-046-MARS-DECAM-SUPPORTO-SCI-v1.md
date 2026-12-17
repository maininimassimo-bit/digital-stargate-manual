# BKL-046 · MARS · Copertura DECam con pixel SCI verificati

Sono state acquisite da NSF NOIRLab quattro pose calibrate DECam r da 150 s, due per Orion e due per M20. Per ciascuna si verificano l'identità di posa, la corrispondenza dei CCD con le maschere DQ, il WCS SCI e la finitezza dei quattro pixel richiesti dal campionamento bilineare. La misura riproduce le maschere e il supporto delle due pose precedenti sulla griglia TAN 257 × 257.

| Campo | Punti con due pose | Punti verificati con quattro | Guadagno |
| --- | ---: | ---: | ---: |
| Orion | 60.471 | 60.766 | 295 |
| M20 | 63.828 | 64.130 | 302 |
| Offset TAN coperti in entrambi i campi | 58.603 | 59.167 | 564 |

Il supporto comune sale dall'88,73% all'89,58%. Nelle quattro pose aggiuntive, ogni posizione con quattro pixel DQ=0 ha anche quattro pixel SCI finiti. La verifica numerica conferma la previsione da DQ su questa griglia e lascia 6.882 posizioni senza supporto comune. Gli stessi offset nei due riquadri rappresentano posizioni celesti diverse.

Il risultato vincola la geometria del futuro confronto MARS e la conservazione dei vuoti. La finitezza di SCI attesta il supporto numerico. Restano da verificare la qualità fotometrica del riferimento e il comportamento nativo di MGC ai bordi e nelle lacune. Nessuna immagine ricostruita, nessuna ammissione e nessun avvio PixInsight.

Dati dell'Astro Data Archive di NSF NOIRLab, Cerro Tololo Inter-American Observatory. [Documentazione dell'archivio e accesso per HDU](https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html).

Due ricalcoli danno gli stessi byte per il rapporto e la maschera. Le immagini SCI originali sono conservate su H e vincolate nell'inventario.

SHA-256 archivio H f0d5734f36a60bfc0d8442c5c3b8a3455e84e309dc5ebfe60b69641774d00b7a.
SHA-256 riscontro 84e3f8af5faa32b25ad5bb7c4da56ce4421a6c4044be0d324adae24aa02c3855.
