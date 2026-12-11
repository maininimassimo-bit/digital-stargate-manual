# BKL-046 · Omega Centauri con WCS Gaia FPR corretta

Entrambi i rami usano le stesse due pose lunghe e le stesse due pose brevi. Varia il solo valore di driz_sep_bits, da 0 a 256. Le pose brevi mantengono i DQ d'archivio. Le 892 chiavi sorgente-posa coincidono fra i due rami e la baseline.

| Maschere pose lunghe | Misure entro il 5% | Sorgenti distinte |
| --- | ---: | ---: |
| Archivio | 1 | 1 |
| Ricalcolo con 0 | 0 | 0 |
| Ricalcolo con 256 | 0 | 0 |

Fra i due rami, 0 casi hanno acquisito l'accordo entro il 5% e 0 lo hanno perso. Il riscontro conserva tutte le transizioni e la fotometria di ogni caso.

Nei 1.024 picchi selezionati prima di leggere le maschere, 764 sono rifiutati in entrambi i rami; 1 sono rifiutati solo con 0; 0 sono rifiutati solo con 256; 259 sono mantenuti in entrambi. I picchi sono candidati transitori individuati dal contrasto, senza etichette fisiche indipendenti.

STWCS nel guest ha confermato la WCS Gaia FPR serializzata prima e dopo ciascun replay. Il risultato riguarda il campione GO-15594 e aggiunge zero chiusure scientifiche. PixInsight è rimasto chiuso.
