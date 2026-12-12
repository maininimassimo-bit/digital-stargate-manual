# M42, effetto della registrazione stimata sulla fotometria appaiata Square

Il test rilegge 16 CR2 scientifici e sei dark verificati. Fissa le identità Gaia e usa 20 stelle per stimare una trasformazione affine dalla posa di riferimento a ogni posa scientifica. Le 24 stelle di verifica non partecipano al fit. Per ciascuna stella di verifica confronta il centro locale misurato e quello predetto dall'affine. Sulle 15 pose non di riferimento le mediane per posa dei residui dei centri variano da circa 0,16 a 0,37 pixel nativi, con massimo inferiore a 0,87.

La fotometria confronta pixfrac 0,7 e 1,0 sulla stessa intersezione di supporto delle quattro combinazioni di centro e pixfrac. Apertura, anello di fondo e dark restano fissi. I massimi del confronto con centri misurati riproducono il precedente rapporto sulla stessa coorte utile.

| Canale | Stelle comparabili | Variazione mediana assoluta del confronto | Variazione massima assoluta | Inversioni di segno |
| --- | ---: | ---: | ---: | ---: |
| R | 23 | 0,39 punti percentuali | 1,55 punti percentuali | 6 |
| G | 24 | 0,29 punti percentuali | 0,93 punti percentuali | 10 |
| B | 23 | 0,50 punti percentuali | 2,63 punti percentuali | 8 |

Il caso riproduce uno spostamento osservato dei centri, lasciando invariata la scala locale dell'apertura. La posa di riferimento fornisce comunque le coordinate delle stelle di verifica. I cambi di segno descrivono il confronto delle aperture e non stabiliscono quale pixfrac sia fotometricamente più accurato. Il test non include un modello di incertezza della calibrazione fisica, non si estende alle altre camere e non usa PixInsight. Nessuna chiusura scientifica.
