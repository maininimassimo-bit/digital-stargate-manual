# BKL-046 · Intersezione Square con registrazione affine su M42

Il calcolo mappa la cella di uscita nella griglia nativa, interseca il quadrilatero con il drop Square e misura l'area nella griglia di riferimento. Le aree calcolate in binary64 sono state confrontate con 800 intersezioni razionali, comprese traslazione, riflessione, scala e shear. Lo scarto massimo è 2,8×10⁻¹⁷ pixel². L'area di un drop isolato si conserva entro 5,6×10⁻¹⁷ pixel².

La prova sulle coordinate archiviate di M42 usa 20 stelle di calibrazione e 24 stelle fuori fit in 15 pose. Su ciascuna stella verifica 25 punti entro ±7 pixel dal centro. Confronta la trasformazione affine completa e lo spostamento del solo centro, usando gli stessi centri stimati. Con pixfrac 1,0 il peso geometrico rosso può cambiare fino a 25,63 punti percentuali dell'area della cella. Con pixfrac 0,7 il massimo fra i canali è 24,19 punti nel verde. Con pixfrac 1,0 la somma sulle tre componenti conserva l'area della cella.

Due repliche hanno impronte identiche. Questa prova misura le aree di sovrapposizione prima della censura degli originali e senza usare i valori dei pixel. Il risultato quantifica l'effetto sulle geometrie osservate. Restano da propagare queste aree alla fotometria sui RAW e da confrontare il comportamento con il processo nativo.
