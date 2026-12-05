# M42 — confronto dei verdi CFA con una risposta Canon 40D pubblicata

Gli spettri Gaia DR4 sono integrati da 400 a 720 nm con la risposta verde misurata da Jiang et al. per Canon 40D. Il modello applica direttamente la risposta alla radianza spettrale e propaga le correlazioni fra campioni. Dopo l'esclusione delle sette variabili segnalate da Gaia DR3, un solo punto zero è stimato sulle 16 stelle di fit. Il test usa 21 stelle indipendenti dal fit, sugli stessi verdi Bayer originali con dark e senza flat.

Con la curva pubblicata, la mediana dello scarto assoluto è 0,029 mag e il P90 è 0,283 mag. Il P90 della sola incertezza casuale Gaia propagata è 0,0043 mag. Spostare la curva di dieci nanometri in entrambe le direzioni cambia alcuni residui fino a 0,049 mag. Le due repliche coincidono.

L'autore del dataset descrive la fotocamera come 40Da mentre gli EXIF indicano 40D. La risposta di laboratorio non comprende il filtro, il telescopio, l'atmosfera o le caratteristiche del singolo esemplare che hanno prodotto i RAW. Lo spostamento della banda è una prova di sensibilità, non un modello della modifica 40Da. Il risultato non qualifica la calibrazione fotometrica. [Dataset M42](https://amor.cms.hu-berlin.de/~rodrigus/datasets.html) · [Misure di Jiang et al.](https://www.gujinwei.org/research/camspec/db.html)
