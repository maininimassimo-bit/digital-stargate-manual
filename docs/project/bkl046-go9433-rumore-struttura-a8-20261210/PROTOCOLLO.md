# Rumore residuo e struttura stellare misurata in A8

Riprodurre integralmente v489 a 850 px sulle due pose F606W da 340 s.
Usare le stesse 25 regioni, gli stessi blocchi 4 × 4 completi, lo stesso
ricampionamento e la stessa varianza che aggrega i pixel riutilizzati.

Per ogni regione usare A8 da 1 s per misurare due indicatori su ogni
blocco completo. Il primo è la media della parte positiva delle
intensità sopra la mediana dei pixel validi della regione. Il secondo
è la radice della media dei quadrati delle differenze orizzontali e
verticali interne al blocco. Le classi sono separate per indicatore e
definite prima di osservare i residui delle pose lunghe.

Ordinare i blocchi della regione e confrontare il primo e l'ultimo
quarto, a parità di conteggio. Usare l'ordine della griglia per le
parità nei punteggi. Richiedere almeno otto blocchi per ciascuna classe
e conservare le regioni escluse. Misurare MAD aggregata e per regione
del residuo normalizzato con riuso dei pixel. Riportare fattore ERR
mediano, intervalli dei punteggi e direzione del confronto per regione.

A8 è un'esposizione distinta ma condivide il campo. Le due classi
possono differire anche per maschera locale e posizione. La misura
cerca un'associazione, senza attribuzione causale o chiusura dell'asse.
