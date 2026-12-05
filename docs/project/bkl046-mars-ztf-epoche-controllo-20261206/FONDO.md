# Fondo ZTF tra epoche diverse, su coordinate di cielo comuni

La WCS e la traslazione mediana delle stelle misurate proiettano i campioni dell'immagine originale su ciascuna epoca di controllo. Si usa il pixel di controllo più vicino e si mantengono dati finiti con DQ zero in entrambe le immagini. Il rapporto fotometrico mediano delle aperture stellari da 7 pixel porta i conteggi della nuova epoca alla scala del riferimento. Il fondo si misura come mediana della differenza nei riquadri appaiati. Quattro fasi controllano il posizionamento dei riquadri e una variante esclude la coda più luminosa comune.

| Campo e ampiezza della regione | Lato riquadro | P90 spaziale attorno alla mediana, senza taglio (DN) | Fold in cui il piano migliora rispetto al solo offset |
|---|---:|---:|---:|
| Orion, 800 px | 64 px | 0,73–0,89 | 21/24 |
| Orion, 800 px | 128 px | 0,49–0,64 | 21/24 |
| Orion, 1504 px | 256 px | 0,59–0,83 | 24/24 |
| M20, 800 px | 64 px | 5,41–6,69 | 23/24 |
| M20, 800 px | 128 px | 3,56–5,48 | 6/22 |

Il P90 è riportato soltanto per fasi con almeno quattro riquadri. I fold usano due insiemi alternati di riquadri spaziali. Fasi ed epoche possono riusare gli stessi pixel nelle immagini di riferimento. Il contrasto fra Orion e M20 persiste dopo il taglio della coda luminosa, ma il piano stimato in M20 non migliora in modo sistematico la scala di 128 px. La posa M20 di riferimento conserva il flag IRSA sullo zero fotometrico. Le differenze possono comprendere fondo osservativo e disallineamento residuo, e non rappresentano l'effetto di MGC.

Il rapporto completo e la sua replica sono archiviati su H con SHA-256 e88f0f8d26ce807f08c8a4635ec8c3f3b0dbf56d6587a426f3198f9c88405da4. Il file pubblico conserva la sintesi riprodotta da entrambe le copie.

    python -B misura-fondo.py RADICE_ARCHIVIO DIRECTORY_EPOCHE nuovo-fondo.json
    python -B riassumi-fondo.py nuovo-fondo.json nuova-sintesi.json
