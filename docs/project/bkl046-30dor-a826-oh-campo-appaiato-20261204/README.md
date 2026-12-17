# 30 Dor A826 — contrasto OH locale e sul campo appaiato

Le quattro pose ESO sono state campionate sulle stesse coordinate celesti della griglia del cubo combinato. Il confronto usa cinque canali in aria, da 6566,23877 a 6571,23877 Å con passo di 1,25 Å. Per ogni coppia si sottrae la prima posa dalla seconda. Si misura quindi il canale centrale rispetto alla media dei due canali laterali, prima a ±1,25 Å e poi a ±2,50 Å. I flussi provengono dall’estensione DATA in unità di 10⁻²⁰ erg s⁻¹ cm⁻² Å⁻¹ per spaxel. I casi conservati richiedono anche varianza finita e positiva nei cinque canali.

I controlli escludono i bordi della copertura comune e i punti a meno di 10″ dal campione. La selezione per bassa intensità e basso gradiente usa solo i quattro canali laterali, senza il canale sotto esame. Le mediane sono misurate per tessere di 16 × 16 spaxel, con circa 50 tessere nella selezione più stretta. Il controllo varia la selezione, trasla la griglia delle tessere e confronta interpolazione bilineare e campionamento più vicino.

| Coppia | Campionamento bilineare, contrasto locale a ±1,25 Å | Contrasto locale a ±2,50 Å | Mediane di campo a ±1,25 e ±2,50 Å |
|---|---:|---:|---:|
| 2 − 1, 7 posizioni | −10 416 | +5 195 | −70, −198 |
| 3 − 1, 3 posizioni | +58 091 | +10 597 | −66, −133 |

Con il campionamento più vicino la coppia 2 − 1 cambia ancora segno al cambiare delle bande laterali. Per 3 − 1 i due contrasti locali conservano segno positivo, su cinque posizioni disponibili. Le altre coppie non hanno punti comuni nel campione con varianza valida in tutti i canali. Nel campo di controllo primario, le mediane delle sei coppie restano entro circa 350 unità in valore assoluto per entrambi i campionamenti e le due larghezze. Gli intervalli tra tessere sono più ampi e sono riportati nel JSON.

Il confronto è sensibile a un fondo differenziale uniforme tra pose. La scala misurata sul campo è molto più piccola dei contrasti locali osservati. Rimangono possibili un effetto di cielo comune alle quattro pose, una variazione locale e differenze di PSF o registrazione in presenza di struttura nebulare. Il doppietto OH registrato nel grezzo fornisce un ingresso verificato per la ricostruzione del modello di sottrazione.

Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova PixInsight è stata eseguita.

[Posa cielo e doppietto OH](../bkl046-30dor-a826-grezzi-cielo-illuminazione-20261204/README.md)
