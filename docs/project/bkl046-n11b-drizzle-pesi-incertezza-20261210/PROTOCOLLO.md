# N11B. Propagazione ERR sui contrasti sensibili ai pesi

Riprodurre integralmente il controllo ERR delle 96 configurazioni. Sullo stesso supporto di entrambe le pose in entrambe le visite, usare le otto configurazioni in cui cambiava il segno con i pesi inversi alla varianza. Per ciascuna confrontare il peso nominale e la coppia di fattori che produceva il contrasto di segno opposto più distante da zero. Risolvere eventuali parità ordinando la coppia di fattori.

Applicare 64 perturbazioni gaussiane indipendenti ai pixel validi di ingresso, con deviazione standard degli ERR FLC espressi in elettroni. Riutilizzare le stesse perturbazioni per i due pesi, mantenendo fisse geometria, centraggio iniziale, maschere DQ e ERR e supporto. Ricalcolare il piano di fondo e il centro fotometrico in uscita per ogni realizzazione. Riprodurre il profilo nominale con il codice precedente e il profilo accelerato prima di usare le simulazioni.

Confrontare con rumore indipendente in uscita, usando per ogni pixel la deviazione standard empirica delle 64 proiezioni. Riportare la dispersione, i percentili 5 e 95 e le inversioni appaiate. Il confronto isola la covarianza generata dal ricampionamento, mantenendo l'ipotesi di indipendenza dei pixel FLC in partenza. Gli intervalli sono descrittivi e condizionati alla selezione delle otto configurazioni della stessa sorgente.
