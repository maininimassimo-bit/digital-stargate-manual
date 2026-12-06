# BKL-046 · SMP31 · Coerenza spaziale dei residui tra pose lunghe

Si ricalcolano le 17 ricostruzioni delle otto pose da 800 s e si
verificano i 51 flussi integrati pubblicati. Per ogni posa si
sottrae il riferimento da 590,7106 s sul supporto già qualificato
e si riporta la differenza alla scala del riferimento. I residui
vengono portati alla stessa FWHM circolare di 1,550 arcsec e alla
griglia del riferimento con gli spostamenti stimati dalle stelle.
Si calcola la media tra template della stessa posa e si confrontano
le otto mappe, con peso uguale per posa.

Entro 2,5 arcsec il coseno tra le mappe di residuo è positivo per
tutte le 28 coppie, con mediana 0,987 (intervallo 0,890–0,996).
Dopo la sottrazione di una media per zona radiale in ciascuna
mappa, tutte le 28 coppie restano positive, con mediana 0,974
(intervallo 0,920–0,992). Il segno concorda in tutte le pose
sull'80,7% dell'area prima della sottrazione e sul 63,9% dopo.

I coseni descrivono l'accordo spaziale delle differenze misurate.
Le coppie riusano le stesse otto pose e tutte condividono la stessa
posa di riferimento. La coerenza può riflettere contributi della
posa di riferimento, del ricampionamento, della calibrazione e della
ricostruzione. Non identifica la causa e non stabilisce la verità
spaziale delle pose realmente sature.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
15a334134c3333be9d28745b1fbfcc5f2b219b094c0339d10e43e52977dfa285.
