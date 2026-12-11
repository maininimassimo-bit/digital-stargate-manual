# BKL-046 · Sensibilità alla centratura dei dither UVIS1 di iaau61

Ho spostato i sei centroidi congelati su una griglia per asse da −0,50 a +0,50 pixel con passo 0,25. Per ogni centro ricalcolo l’appartenenza dei pixel interi alle due aperture e la mediana dell’anello di fondo. Mantengo la stessa maschera DQ, la PAM, la soglia minima di supporto del fondo e i raggi di 5 e 10 pixel. A spostamento nullo le somme e gli scarti riproducono il precedente rapporto. [Protocollo](protocollo.json)

Per F438W−F814W lo scarto nominale di 20,51 mmag resta fra 13,61 e 20,69 mmag quando applico lo stesso offset a tutte e quattro le pose del confronto. Se gli offset possono variare per posa, la griglia valida produce un intervallo da 6,28 a 28,99 mmag. Il segno resta positivo, ma il minimo scende a 1,64 volte l’incertezza nominale ERR più fondo per settori. Per F438W−F606W l’intervallo con offset indipendenti va da 2,06 a 27,13 mmag. [Riscontro](riscontro.json)

Le combinazioni della griglia sono una misura deterministica di sensibilità. Gli offset non sono campioni di una distribuzione della centratura e l’incertezza formale usata nei rapporti resta quella del centro nominale. Il risultato mostra che la soglia di tre volte il rumore nominale dipende dal centro scelto. L’asse FILTER_COLOR/2 resta aperto.

